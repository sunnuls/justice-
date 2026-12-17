use std::fs;
use std::io::{Cursor, Write};
use aes_gcm::{aead::Aead, Aes256Gcm, KeyInit, Nonce};
use rand::RngCore;
use serde_json::Value;
use zip::write::FileOptions;
use zip::ZipWriter;

const SALT: &[u8; 16] = b"justice_salt_01!";

fn derive_key(hw: &str) -> [u8; 32] {
    let mut key = [0u8; 32];
    let hb = hw.as_bytes();
    let sb = SALT.as_slice();
    for i in 0..32 {
        key[i] = hb.get(i % hb.len()).copied().unwrap_or(0)
            ^ sb[i % sb.len()]
            ^ (i as u8);
    }
    key
}

fn hwid() -> String {
    let host = hostname::get()
        .map(|h| h.to_string_lossy().to_string())
        .unwrap_or_else(|_| "unknown".into());
    let user = std::env::var("USER")
        .or_else(|_| std::env::var("USERNAME"))
        .unwrap_or_else(|_| "unknown".into());
    let plat = std::env::consts::OS;
    format!("{}|{}|{}", host, user, plat)
}

pub fn create_encrypted_zip(data: &Value) -> Option<String> {
    let json_str = serde_json::to_string_pretty(data).ok()?;
    if json_str.len() < 10 {
        return None;
    }

    let mut zip_buf = Cursor::new(Vec::new());
    {
        let mut zip = ZipWriter::new(&mut zip_buf);
        let opts = FileOptions::default()
            .compression_method(zip::CompressionMethod::Deflated)
            .unix_permissions(0o644);
        let _ = zip.start_file("data.json", opts);
        let _ = zip.write_all(json_str.as_bytes());
        let _ = zip.finish();
    }

    let zip_data = zip_buf.into_inner();
    let key = derive_key(&hwid());
    let cipher = Aes256Gcm::new_from_slice(&key).ok()?;
    let mut nonce_bytes = [0u8; 12];
    rand::thread_rng().fill_bytes(&mut nonce_bytes);
    let nonce = Nonce::from_slice(&nonce_bytes);
    let ciphertext = cipher.encrypt(nonce, zip_data.as_ref()).ok()?;

    let mut final_buf = Vec::with_capacity(12 + ciphertext.len());
    final_buf.extend_from_slice(&nonce_bytes);
    final_buf.extend_from_slice(&ciphertext);

    let out_path = std::env::temp_dir().join(format!(
        "justice_{}.bin",
        hwid().replace(['|', '/', '\\'], "_")
    ));
    if fs::write(&out_path, &final_buf).is_ok() {
        Some(out_path.to_string_lossy().to_string())
    } else {
        None
    }
}