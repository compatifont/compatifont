/// The version of the build.
pub const VERSION: &str = "6.99.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CaladeaCF-Regular.ttf",
        include_bytes!("../files/CaladeaCF-Regular.ttf"),
        "c74857c67e190ee5cbcb74e8caa63a41bf7c333b2c3afb44b13345e300a0334b",
    ),
    (
        "CaladeaCF-Bold.ttf",
        include_bytes!("../files/CaladeaCF-Bold.ttf"),
        "9649e1a8c7648bc468dd694011c75548b3dafac3f756055f324bb42d8cefce42",
    ),
    (
        "CaladeaCF-Italic.ttf",
        include_bytes!("../files/CaladeaCF-Italic.ttf"),
        "eac9073810b9a53b5b6a5caf6d3ccec73788cdf737ae6777de68f8941ed9eaa7",
    ),
    (
        "CaladeaCF-BoldItalic.ttf",
        include_bytes!("../files/CaladeaCF-BoldItalic.ttf"),
        "056e0f129632a9b9736a97de96b028385b754e29534f02fd2749e79e649be920",
    ),
];
