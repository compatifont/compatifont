/// The version of the build.
pub const VERSION: &str = "6.00.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "PlumeriaCF-Regular.ttf",
        include_bytes!("../files/PlumeriaCF-Regular.ttf"),
        "c501b0b3a9d1ec0ae5313887f20cc97bf9cf2678273fdc1ba155403c537dbca8",
    ),
    (
        "PlumeriaCF-Bold.ttf",
        include_bytes!("../files/PlumeriaCF-Bold.ttf"),
        "05f00450ae9c72afcd14d955e05389108c51547680f350e2f047d6729751f125",
    ),
];
