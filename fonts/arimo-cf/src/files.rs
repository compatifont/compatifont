/// The version of the build.
pub const VERSION: &str = "7.06.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoCF-Regular.ttf",
        include_bytes!("../files/ArimoCF-Regular.ttf"),
        "96d3595d3cc61cd52ae03061e67dbbb86629121ca723f880b51a529510fcdfee",
    ),
    (
        "ArimoCF-Bold.ttf",
        include_bytes!("../files/ArimoCF-Bold.ttf"),
        "c6efc100fd4e027cd0861eb13c87017d812c3b6720de3143ac05761d379d6703",
    ),
    (
        "ArimoCF-Italic.ttf",
        include_bytes!("../files/ArimoCF-Italic.ttf"),
        "f847cc3aa337daad601bf6e2a5a28f575cce2841a508125695664fcd406db8c3",
    ),
    (
        "ArimoCF-BoldItalic.ttf",
        include_bytes!("../files/ArimoCF-BoldItalic.ttf"),
        "6315c0e8d90bfbc90339b6006b4e3c46ab8e48c05d0e0711d5204099ae3a13e4",
    ),
];
