// scanner.rs — поиск кошельков
use crate::platform::get_wallet_targets;
use std::path::PathBuf;

#[derive(Debug, Clone)]
pub struct FoundWallet {
    pub name: String,
    pub source_path: PathBuf,
    pub files: Vec<PathBuf>,
}

pub fn scan(targets_filter: &[String]) -> Vec<FoundWallet> {
    let all_targets = get_wallet_targets();
    let mut found = Vec::new();

    for target in &all_targets {
        if !targets_filter.is_empty() && !targets_filter.contains(&target.name) {
            continue;
        }

        for path in &target.paths {
            if !path.exists() {
                continue;
            }

            let files = collect_files(path);
            if !files.is_empty() {
                println!("[+] Found {}: {} files", target.name, files.len());
                found.push(FoundWallet {
                    name: target.name.clone(),
                    source_path: path.clone(),
                    files,
                });
            }
        }
    }

    found
}

fn collect_files(dir: &PathBuf) -> Vec<PathBuf> {
    let mut files = Vec::new();
    if dir.is_file() {
        files.push(dir.clone());
        return files;
    }

    if let Ok(entries) = std::fs::read_dir(dir) {
        for entry in entries.flatten() {
            let path = entry.path();
            if path.is_file() {
                files.push(path);
            } else if path.is_dir() {
                files.extend(collect_files(&path));
            }
        }
    }
    files
}