//! The commands a person types, from `commands.py`: with this program's own name, in the form this
//! system takes, for the sentences that name one.

use std::path::Path;

const NAME: &str = "penguinslicer-connector";

/// How this program is started from the folder it is in.
#[derive(Clone, Debug)]
pub struct Typed {
    start: String,
    /// The file has a name that no sentence can give, so it is renamed first.
    rename_first: bool,
}

impl Typed {
    pub fn of(program: &Path) -> Self {
        let name = program.file_name().unwrap_or_default().to_string_lossy();
        Self::on(&name, cfg!(windows))
    }

    fn on(name: &str, windows: bool) -> Self {
        let bare = |c: char| c.is_ascii_alphanumeric() || "._-".contains(c);
        // PowerShell and `cmd.exe` have no one form for a quoted name.
        let quoted = |c: char| !windows && !c.is_control() && !"\"'$`%\u{fffd}".contains(c);
        let start = if windows { ".\\" } else { "./" };
        if !name.is_empty() && name.chars().all(bare) {
            Self { start: format!("{start}{name}"), rename_first: false }
        } else if !name.is_empty() && name.chars().all(quoted) {
            Self { start: format!("{start}'{name}'"), rename_first: false }
        } else {
            Self { start: format!("{start}{}", plain(windows)), rename_first: true }
        }
    }

    /// The command as it is typed.
    pub fn form(&self, command: &str) -> String {
        format!("{} {command}", self.start)
    }

    /// The command as a sentence names it.
    pub fn say(&self, command: &str) -> String {
        let first = if self.rename_first {
            format!(" (rename this file to {} first)", &self.start[2..])
        } else {
            String::new()
        };
        format!("`{}`{first}", self.form(command))
    }
}

fn plain(windows: bool) -> String {
    format!("{NAME}{}", if windows { ".exe" } else { "" })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn each_system_has_its_form() {
        let said = |name, windows| Typed::on(name, windows).say("pair");
        assert_eq!(said("penguinslicer-connector", false), "`./penguinslicer-connector pair`");
        assert_eq!(said("penguinslicer-connector.exe", true), "`.\\penguinslicer-connector.exe pair`");
        assert_eq!(said("connector (1)", false), "`./'connector (1)' pair`");
        let renamed = "`.\\penguinslicer-connector.exe pair` (rename this file to \
                       penguinslicer-connector.exe first)";
        assert_eq!(said("connector (1).exe", true), renamed);
        #[cfg(not(windows))]
        for odd in ["it's", "a`b", "", "a\nb"] {
            assert_eq!(
                said(odd, false),
                "`./penguinslicer-connector pair` (rename this file to penguinslicer-connector first)"
            );
        }
    }
}
