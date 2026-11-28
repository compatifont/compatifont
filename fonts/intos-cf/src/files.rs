/// A font file of the family.
#[derive(Clone, Copy, Debug)]
pub struct FontFile {
    /// The file's name in the crate's folder.
    pub name: &'static str,
    /// The file's bytes.
    pub bytes: &'static [u8],
    /// The SHA-256 of the bytes, in lowercase hexadecimal.
    pub sha256: &'static str,
}

/// The version of the build.
pub const VERSION: &str = "2.01.1";

/// The files of the build, one for each face.
pub const FILES: &[FontFile] = &[
    FontFile {
        name: "IntosCF-Regular.ttf",
        bytes: include_bytes!("../files/IntosCF-Regular.ttf"),
        sha256: "b6f79536edf086598f9a8eed46717bddcfa49992ee4e60bd32771f642175ba4e",
    },
    FontFile {
        name: "IntosCF-Bold.ttf",
        bytes: include_bytes!("../files/IntosCF-Bold.ttf"),
        sha256: "9b482786e17e76a3017c4e87dd56a74bcc46a473192f0dc71de0c052cc2a93ce",
    },
    FontFile {
        name: "IntosCF-Italic.ttf",
        bytes: include_bytes!("../files/IntosCF-Italic.ttf"),
        sha256: "5bdb3747d1832001a04525cc0068097f86d718a8d6bd4e840b13301af1376c68",
    },
    FontFile {
        name: "IntosCF-BoldItalic.ttf",
        bytes: include_bytes!("../files/IntosCF-BoldItalic.ttf"),
        sha256: "c3bc7210984fc592a35f5771797c6a3e23f963d6bade13d0b1456718b916f69d",
    },
];
