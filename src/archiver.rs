// archiver.rs — ZIP + AES-256-GCM поверх архива
use crate::extractor::ExtractedWallet;
use std::fs::{self, File};
use std::io::{self, Cursor, Read, Write};
use std::path::PathBuf;
use zip::write::FileOptions;
use zip::ZipWriter;

use aes_gcm::{
    aead::{Aead, KeyInit},
    Aes256Gcm, Nonce,
};
use pbkdf2::pbkdf2_hmac;
use sha2::Sha256;
use rand::{rngs::OsRng, Rng};
use base64::{engine::general_purpose::STANDARD as B64, Engine};

const SALT_LEN: usize = 16;
const NONCE_LEN: usize = 12;
const PBKDF2_ITERS: u32 = 100_000;

pub fn create_encrypted_archive(
    wallets: &[ExtractedWallet],
    output_dir: &PathBuf,
    password: &str,
) -> io::Result<PathBuf> {
    fs::create_dir_all(output_dir)?;

    // 1. Собираем ZIP в память
    let mut zip_buf: Vec<u8> = Vec::new();
    {
        let cursor = Cursor::new(&mut zip_buf);
        let mut zw = ZipWriter::new(cursor);
        let options = FileOptions::default()
            .compression_method(zip::CompressionMethod::Deflated);

        for wallet in wallets {
            add_directory_to_zip(&mut zw, &wallet.staging_dir, &wallet.staging_dir, &options)?;
        }
        zw.finish()?;
    }
    println!("[+] ZIP built: {} bytes", zip_buf.len());

    // 2. Генерируем соль и nonce
    let mut salt = [0u8; SALT_LEN];
    let mut nonce_bytes = [0u8; NONCE_LEN];
    OsRng.fill(&mut salt);
    OsRng.fill(&mut nonce_bytes);

    // 3. Выводим ключ из пароля через PBKDF2
    let mut key = [0u8; 32];
    pbkdf2_hmac::<Sha256>(password.as_bytes(), &salt, PBKDF2_ITERS, &mut key);

    // 4. Шифруем AES-256-GCM
    let cipher = Aes256Gcm::new_from_slice(&key)
        .map_err(|e| io::Error::other(format!("cipher init: {}", e)))?;
    let nonce = Nonce::from_slice(&nonce_bytes);

    let ciphertext = cipher
        .encrypt(nonce, zip_buf.as_ref())
        .map_err(|e| io::Error::other(format!("encrypt: {}", e)))?;

    // 5. Формат файла: [salt(16)][nonce(12)][ciphertext]
    let timestamp = chrono::Local::now().format("%Y%m%d_%H%M%S");
    let archive_name = format!("wallet_backup_{}.zip.enc", timestamp);
    let archive_path = output_dir.join(&archive_name);

    let mut out = File::create(&archive_path)?;
    out.write_all(&salt)?;
    out.write_all(&nonce_bytes)?;
    out.write_all(&ciphertext)?;
    out.flush()?;

    println!("[+] Encrypted archive: {:?}", archive_path);
    println!("[+] Format: salt(16) + nonce(12) + AES-256-GCM ciphertext");
    Ok(archive_path)
}

fn add_directory_to_zip(
    zip: &mut ZipWriter<Cursor<&mut Vec<u8>>>,
    base: &PathBuf,
    dir: &PathBuf,
    options: &FileOptions,
) -> io::Result<()> {
    if dir.is_file() {
        if let Ok(rel) = dir.strip_prefix(base) {
            let name = rel.to_string_lossy().replace('\\', "/");
            if name.is_empty() { return Ok(()); }
            zip.start_file(&name, *options)
                .map_err(|e| io::Error::other(format!("zip start: {}", e)))?;
            let data = fs::read(dir)?;
            zip.write_all(&data)?;
        }
        return Ok(());
    }

    let walker = walkdir::WalkDir::new(dir).follow_links(false);
    for entry in walker.into_iter().filter_map(|e| e.ok()) {
        if !entry.file_type().is_file() { continue; }
        let path = entry.path().to_path_buf();
        if let Ok(rel) = path.strip_prefix(base) {
            let name = rel.to_string_lossy().replace('\\', "/");
            zip.start_file(&name, *options)
                .map_err(|e| io::Error::other(format!("zip start: {}", e)))?;
            let mut f = File::open(&path)?;
            let mut buf = Vec::new();
            f.read_to_end(&mut buf)?;
            zip.write_all(&buf)?;
        }
    }
    Ok(())
}

// ─── Дешифровка (для проверки / восстановления) ───
pub fn decrypt_archive(archive_path: &PathBuf, password: &str) -> io::Result<Vec<u8>> {
    let mut data = fs::read(archive_path)?;
    if data.len() < SALT_LEN + NONCE_LEN {
        return Err(io::Error::other("archive too small"));
    }
    let nonce_bytes = data.drain(..NONCE_LEN).collect::<Vec<_>>();
    let salt = data.drain(..SALT_LEN).collect::<Vec<_>>();
    let ciphertext = data;

    let mut key = [0u8; 32];
    pbkdf2_hmac::<Sha256>(password.as_bytes(), &salt, PBKDF2_ITERS, &mut key);

    let cipher = Aes256Gcm::new_from_slice(&key)
        .map_err(|e| io::Error::other(format!("cipher init: {}", e)))?;
    let nonce = Nonce::from_slice(&nonce_bytes);

    cipher
        .decrypt(nonce, ciphertext.as_ref())
        .map_err(|e| io::Error::other(format!("decrypt: {}", e)))
}

#[allow(dead_code)]
pub fn b64(data: &[u8]) -> String {
    B64.encode(data)
}