// config.rs — чтение config.json
use serde::{Deserialize, Serialize};
use std::fs;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Config {
    pub telegram_bot_token: String,
    pub telegram_chat_id: String,
    pub backup_password: String,
    pub output_dir_windows: String,
    pub output_dir_macos: String,
    pub targets: Vec<String>,
}

impl Config {
    pub fn load(path: &str) -> Result<Self, Box<dyn std::error::Error>> {
        let content = fs::read_to_string(path)?;
        let cfg: Config = serde_json::from_str(&content)?;
        Ok(cfg)
    }

    pub fn output_dir(&self) -> &str {
        if cfg!(target_os = "windows") {
            &self.output_dir_windows
        } else {
            &self.output_dir_macos
        }
    }
}