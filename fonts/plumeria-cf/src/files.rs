/// The version of the build.
pub const VERSION: &str = "6.00.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "PlumeriaCF-Regular.ttf",
        include_bytes!("../files/PlumeriaCF-Regular.ttf"),
        "bb9a8b90d3d8a9d698a6ef47ed89fc36c8eda3d3511c4cdde2e824a01472805e",
    ),
    (
        "PlumeriaCF-Bold.ttf",
        include_bytes!("../files/PlumeriaCF-Bold.ttf"),
        "af900446d5070660a689f7f3c15365234c4a85ca5ca8e6619b5ed6dc16ab634d",
    ),
];
