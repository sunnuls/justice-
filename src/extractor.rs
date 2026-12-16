use crate::scanner::FoundWallet;
use std::fs;
use std::io;
use std::path::PathBuf;

pub struct ExtractedWallet {
    pub name: String,
    pub staging_dir: PathBuf,
}

pub fn extract_to_staging(wallets: &[FoundWallet], staging_root: &PathBuf) -> io::Result<Vec<ExtractedWallet>> {
    fs::create_dir_all(staging_root)?;
    let mut extracted = Vec::new();

    for w in wallets {
        let dest = staging_root.join(&w.name);
        fs::create_dir_all(&dest)?;

        for file in &w.files {
            if let Some(rel) = file.strip_prefix(&w.source_path).ok() {
                let target = dest.join(rel);
                if let Some(parent) = target.parent() {
                    fs::create_dir_all(parent)?;
                }
                match fs::copy(file, &target) {
                    Ok(_) => {}
                    Err(e) => {
                        eprintln!("[!] Copy failed {:?}: {}", file, e);
                    }
                }
            }
        }

        println!("[+] Extracted {} to {:?}", w.name, dest);
        extracted.push(ExtractedWallet {
            name: w.name.clone(),
            staging_dir: dest,
        });
    }

    Ok(extracted)
}