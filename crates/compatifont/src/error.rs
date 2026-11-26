use std::fmt;

/// Why a description or a check cannot be read.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Error {
    /// The text is no TOML of the file's form: a syntax error, a missing or unknown key, or a
    /// value of the wrong type. Holds the TOML reader's message.
    Toml(String),
    /// The file's `format` is not [`crate::FORMAT`].
    Format(u32),
    /// A value breaks a rule of the format that the TOML form cannot express. Holds the rule
    /// in words.
    Rule(String),
}

impl Error {
    pub(crate) fn rule(text: impl Into<String>) -> Self {
        Self::Rule(text.into())
    }
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Toml(message) => write!(f, "{message}"),
            Self::Format(format) => write!(
                f,
                "format {format} is not known; this reader knows format {}",
                crate::FORMAT
            ),
            Self::Rule(rule) => write!(f, "{rule}"),
        }
    }
}

impl std::error::Error for Error {}

impl From<toml::de::Error> for Error {
    fn from(error: toml::de::Error) -> Self {
        Self::Toml(error.to_string())
    }
}
