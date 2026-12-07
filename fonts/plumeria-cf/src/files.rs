/// The version of the build.
pub const VERSION: &str = "6.00.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "PlumeriaCF-Regular.ttf",
        include_bytes!("../files/PlumeriaCF-Regular.ttf"),
        "c156f0b331a516de9f760267df56c6d942eb96a7c3d8aa00beeda0f6f83f81a6",
    ),
    (
        "PlumeriaCF-Bold.ttf",
        include_bytes!("../files/PlumeriaCF-Bold.ttf"),
        "ec097c98b54cc88a39bde8a3d15b16c4cd93248e8a2efcaeb74326706dd3ebf3",
    ),
];
