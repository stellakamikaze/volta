//! The DMG has no installer to put the app's CLI on PATH.

use std::io;
use std::path::Path;

fn herdr_bundle(exe: &Path) -> bool {
    // Volta: its own bundle owns the CLI link too, and takes it over from Herdr's. Before 12/11/2026
    // the bundle was `Volta Celeste.app`; an install updated in place keeps that folder with the new executable.
    exe.is_absolute()
        && (exe.ends_with("Herdr.app/Contents/MacOS/Herdr")
            || exe.ends_with("Volta.app/Contents/MacOS/Volta")
            || exe.ends_with("Volta Celeste.app/Contents/MacOS/Volta Celeste")
            || exe.ends_with("Volta Celeste.app/Contents/MacOS/Volta"))
}

fn installed_bundle(exe: &Path) -> bool {
    herdr_bundle(exe)
        && !exe.starts_with("/Volumes")
        && !exe.components().any(|c| c.as_os_str() == "AppTranslocation" || c.as_os_str() == "target")
}

pub(super) fn ensure(home: &Path, exe: &Path) -> io::Result<()> {
    if !installed_bundle(exe) {
        return Ok(());
    }
    let link = home.join(".local/bin/herdr-app");
    match std::fs::symlink_metadata(&link) {
        Ok(meta) if meta.file_type().is_symlink() => {
            let target = std::fs::read_link(&link)?;
            if target == exe {
                return Ok(());
            }
            let resolved = if target.is_absolute() { target } else { link.parent().unwrap().join(target) };
            if !herdr_bundle(&resolved) {
                return Ok(());
            }
            std::fs::remove_file(&link)?;
        }
        Ok(_) => return Ok(()),
        Err(e) if e.kind() == io::ErrorKind::NotFound => {}
        Err(e) => return Err(e),
    }
    std::fs::create_dir_all(link.parent().unwrap())?;
    std::os::unix::fs::symlink(exe, link)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::symlink;

    #[test]
    fn repairs_only_our_cli_link() {
        let home = std::env::temp_dir().join(format!("herdr-cli-link-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&home);
        std::fs::create_dir_all(&home).unwrap();
        let exe = home.join("Applications/Herdr.app/Contents/MacOS/Herdr");
        let link = home.join(".local/bin/herdr-app");
        ensure(&home, &exe).unwrap();
        assert_eq!(std::fs::read_link(&link).unwrap(), exe);
        // Running it again leaves the same link alone.
        ensure(&home, &exe).unwrap();
        assert_eq!(std::fs::read_link(&link).unwrap(), exe);

        for old in [
            home.join("old/Herdr.app/Contents/MacOS/Herdr"),
            "../../Applications/Herdr.app/Contents/MacOS/Herdr".into(),
            "/Volumes/Herdr/Herdr.app/Contents/MacOS/Herdr".into(),
            "/private/var/folders/AppTranslocation/old/d/Herdr.app/Contents/MacOS/Herdr".into(),
        ] {
            std::fs::remove_file(&link).unwrap();
            symlink(old, &link).unwrap();
            ensure(&home, &exe).unwrap();
            assert_eq!(std::fs::read_link(&link).unwrap(), exe);
        }
        let old = home.join("previous/Herdr.app/Contents/MacOS/Herdr");
        std::fs::create_dir_all(old.parent().unwrap()).unwrap();
        std::fs::write(&old, "previous executable").unwrap();
        std::fs::remove_file(&link).unwrap();
        symlink(&old, &link).unwrap();
        ensure(&home, &exe).unwrap();
        assert_eq!(std::fs::read_link(&link).unwrap(), exe);
        assert_eq!(std::fs::read_to_string(&old).unwrap(), "previous executable");

        std::fs::remove_file(&link).unwrap();
        std::fs::write(&link, "personal CLI").unwrap();
        ensure(&home, &exe).unwrap();
        assert_eq!(std::fs::read_to_string(&link).unwrap(), "personal CLI");
        std::fs::remove_file(&link).unwrap();
        let foreign = home.join("other-app");
        symlink(&foreign, &link).unwrap();
        ensure(&home, &exe).unwrap();
        assert_eq!(std::fs::read_link(&link).unwrap(), foreign);
        std::fs::remove_file(&link).unwrap();

        for skipped in [
            "/Volumes/Herdr/Herdr.app/Contents/MacOS/Herdr",
            "/private/var/folders/AppTranslocation/random/d/Herdr.app/Contents/MacOS/Herdr",
            "/work/target/debug/Herdr.app/Contents/MacOS/Herdr",
            "/work/target/debug/herdr-app",
            "/Applications/Other.app/Contents/MacOS/Herdr",
        ] {
            ensure(&home, Path::new(skipped)).unwrap();
            assert!(link.symlink_metadata().is_err(), "{skipped}");
        }
        std::fs::remove_dir_all(home).unwrap();
    }

    #[test]
    fn volta_celeste_takes_over_the_herdr_link() {
        let home = std::env::temp_dir().join(format!("volta-cli-link-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&home);
        std::fs::create_dir_all(home.join(".local/bin")).unwrap();
        let link = home.join(".local/bin/herdr-app");
        symlink(home.join("Applications/Herdr.app/Contents/MacOS/Herdr"), &link).unwrap();
        let celeste = home.join("Applications/Volta Celeste.app/Contents/MacOS/Volta Celeste");
        ensure(&home, &celeste).unwrap();
        assert_eq!(std::fs::read_link(&link).unwrap(), celeste);
        ensure(&home, Path::new("/Applications/Volta Celeste.app/Contents/MacOS/Herdr")).unwrap();
        assert_eq!(std::fs::read_link(&link).unwrap(), celeste);
        // The renamed bundle takes the link over from the old one.
        let volta = home.join("Applications/Volta.app/Contents/MacOS/Volta");
        ensure(&home, &volta).unwrap();
        assert_eq!(std::fs::read_link(&link).unwrap(), volta);
        std::fs::remove_dir_all(home).unwrap();
    }
}
