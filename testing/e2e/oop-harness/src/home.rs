//! Temporary working directory of one topology.

use std::fs;
use std::path::{Path, PathBuf};

use anyhow::Result;
use serde_json::Value;
use tempfile::TempDir;

/// A temporary directory removed on drop. Each process of a topology gets a
/// sub-directory holding its config and its captured log.
#[derive(Debug)]
pub struct Home {
    dir: TempDir,
}

impl Home {
    pub fn new() -> Result<Self> {
        Ok(Self {
            dir: tempfile::tempdir()?,
        })
    }

    #[must_use]
    pub fn path(&self) -> &Path {
        self.dir.path()
    }

    /// Creates a new sub-directory; fails if it already exists.
    pub fn create_dir(&self, name: &str) -> Result<PathBuf> {
        let path = self.dir.path().join(name);
        fs::create_dir(&path)?;
        Ok(path)
    }
}

/// Writes `config` as `<dir>/<file>` (JSON is valid YAML) and returns the path.
pub fn write_config(dir: &Path, file: &str, config: &Value) -> Result<PathBuf> {
    let path = dir.join(file);
    fs::write(&path, config.to_string())?;
    Ok(path)
}

/// Reads a config previously written with [`write_config`].
pub fn read_config(path: &Path) -> Result<Value> {
    Ok(serde_json::from_slice(&fs::read(path)?)?)
}
