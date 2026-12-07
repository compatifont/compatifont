/// The version of the build.
pub const VERSION: &str = "5.33.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "VardaCF-Regular.ttf",
        include_bytes!("../files/VardaCF-Regular.ttf"),
        "22923f284dd67842af71c2951f58f92f4454e550390fd450cb8fec8769fcab65",
    ),
    (
        "VardaCF-Bold.ttf",
        include_bytes!("../files/VardaCF-Bold.ttf"),
        "82d84b06928f7f1065e72a3708c24bdb77fe86418ca5a26bb36a240315b5928c",
    ),
    (
        "VardaCF-Italic.ttf",
        include_bytes!("../files/VardaCF-Italic.ttf"),
        "04bcd489dbf894a3ac34554bb74ca0686ff1582961bf43cfa9059b957f700947",
    ),
    (
        "VardaCF-BoldItalic.ttf",
        include_bytes!("../files/VardaCF-BoldItalic.ttf"),
        "ec9deab86477c0fde40eeb87efce82f03b76a3aa66807f250751f114e604f359",
    ),
];
