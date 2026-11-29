/// The version of the build.
pub const VERSION: &str = "6.27.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CelebornCF-Regular.ttf",
        include_bytes!("../files/CelebornCF-Regular.ttf"),
        "31ea577e816abe33ac68a931c974bba166d1d9e6fe8ae4daf5429bd921b1fd16",
    ),
    (
        "CelebornCF-Bold.ttf",
        include_bytes!("../files/CelebornCF-Bold.ttf"),
        "f92c62235d82751bb60c60fc36c3c31e1c9af1a3eee588283859be68bee6bb8c",
    ),
    (
        "CelebornCF-Italic.ttf",
        include_bytes!("../files/CelebornCF-Italic.ttf"),
        "0fdc84800d92035dbb50ab386171a81c568e2779f0b42074b777444543d0d69a",
    ),
    (
        "CelebornCF-BoldItalic.ttf",
        include_bytes!("../files/CelebornCF-BoldItalic.ttf"),
        "c2c88ecedfcc13b22a7b054627c1106a5f2534626aca55cf382e4498b76b9bdb",
    ),
];
