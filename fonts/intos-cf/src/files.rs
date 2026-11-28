/// The version of the build.
pub const VERSION: &str = "2.01.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "IntosCF-Regular.ttf",
        include_bytes!("../files/IntosCF-Regular.ttf"),
        "b6f79536edf086598f9a8eed46717bddcfa49992ee4e60bd32771f642175ba4e",
    ),
    (
        "IntosCF-Bold.ttf",
        include_bytes!("../files/IntosCF-Bold.ttf"),
        "9b482786e17e76a3017c4e87dd56a74bcc46a473192f0dc71de0c052cc2a93ce",
    ),
    (
        "IntosCF-Italic.ttf",
        include_bytes!("../files/IntosCF-Italic.ttf"),
        "5bdb3747d1832001a04525cc0068097f86d718a8d6bd4e840b13301af1376c68",
    ),
    (
        "IntosCF-BoldItalic.ttf",
        include_bytes!("../files/IntosCF-BoldItalic.ttf"),
        "c3bc7210984fc592a35f5771797c6a3e23f963d6bade13d0b1456718b916f69d",
    ),
];
