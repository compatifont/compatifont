/// The version of the build.
pub const VERSION: &str = "6.99.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CaladeaCF-Regular.ttf",
        include_bytes!("../files/CaladeaCF-Regular.ttf"),
        "45eb9fe521d9c7520cc4087a2423c580d1856536daa37eb3b75222045ddfe22a",
    ),
    (
        "CaladeaCF-Bold.ttf",
        include_bytes!("../files/CaladeaCF-Bold.ttf"),
        "771bcdc73d33f43a618994822290c985832f897ce5e053ea5791dcf728dccd6a",
    ),
    (
        "CaladeaCF-Italic.ttf",
        include_bytes!("../files/CaladeaCF-Italic.ttf"),
        "c1bb01f6732d7f18e3192b041ddae234448914392bbdb8442f8730c4a3c1cf14",
    ),
    (
        "CaladeaCF-BoldItalic.ttf",
        include_bytes!("../files/CaladeaCF-BoldItalic.ttf"),
        "20fae9afdabd50e983d8f726d55f88ab767d21431d3c01b3c7c2cf451a77557d",
    ),
];
