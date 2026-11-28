/// The version of the build.
pub const VERSION: &str = "6.27.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CelebornCF-Regular.ttf",
        include_bytes!("../files/CelebornCF-Regular.ttf"),
        "58402995cc7e3d6f5247bb5c9646c218e457e4640925f24a800de6cf44d7e9e1",
    ),
    (
        "CelebornCF-Bold.ttf",
        include_bytes!("../files/CelebornCF-Bold.ttf"),
        "3c98a2fd56fd3b1c717cc80713c62c29ce691ab47fc801a98eb6d470dcad2170",
    ),
    (
        "CelebornCF-Italic.ttf",
        include_bytes!("../files/CelebornCF-Italic.ttf"),
        "ae0e5df88c0cf6ddcfb6d997b9e003ec5783a28d3fe8dfb65a90c1968ea5175b",
    ),
    (
        "CelebornCF-BoldItalic.ttf",
        include_bytes!("../files/CelebornCF-BoldItalic.ttf"),
        "b0993170bc03e89d36e367ef6ee94a0368467fc92f2cb437270dded27776764b",
    ),
];
