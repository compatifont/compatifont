/// The version of the build.
pub const VERSION: &str = "7.06.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoCF-Regular.ttf",
        include_bytes!("../files/ArimoCF-Regular.ttf"),
        "67d77e437f01f4ee875675fa0bd4246b6d22e6f259ee913c1fd89d1b7b9572cf",
    ),
    (
        "ArimoCF-Bold.ttf",
        include_bytes!("../files/ArimoCF-Bold.ttf"),
        "94b56dd433ae6d3db181bbe8bfd00be65230f6c4ffa9170fc3974282eafbd2a8",
    ),
    (
        "ArimoCF-Italic.ttf",
        include_bytes!("../files/ArimoCF-Italic.ttf"),
        "9443427c29ddf631cea01a4324269890a9a8a9b1a4a7b24360e7398944c6f408",
    ),
    (
        "ArimoCF-BoldItalic.ttf",
        include_bytes!("../files/ArimoCF-BoldItalic.ttf"),
        "3f92391168d37f916dc8112270a723fb9946edeb73cf33d9c348c46ed00ff9fc",
    ),
];
