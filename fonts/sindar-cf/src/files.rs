/// The version of the build.
pub const VERSION: &str = "5.71.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "SindarCF-Regular.ttf",
        include_bytes!("../files/SindarCF-Regular.ttf"),
        "11b99330b1b96c968fd0bf5985e4cd5091cf46c8e80b7edf48bf0b118ae5e856",
    ),
    (
        "SindarCF-Bold.ttf",
        include_bytes!("../files/SindarCF-Bold.ttf"),
        "e8637aa89284e5c9c50c5fb9500164b93c1d73a7b1f7edfea3b889a951833377",
    ),
    (
        "SindarCF-Italic.ttf",
        include_bytes!("../files/SindarCF-Italic.ttf"),
        "8013829ccd505089c0f3c7ce6d41da7767cbeb91783d3539813625fc1f8ef335",
    ),
    (
        "SindarCF-BoldItalic.ttf",
        include_bytes!("../files/SindarCF-BoldItalic.ttf"),
        "e517d79cd3911fec1f8f0b80be639791f021416e2500e4f109e8796531f88ff6",
    ),
];
