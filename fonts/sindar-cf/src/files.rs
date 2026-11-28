/// The version of the build.
pub const VERSION: &str = "5.71.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "SindarCF-Regular.ttf",
        include_bytes!("../files/SindarCF-Regular.ttf"),
        "c12548d037259eafc4f710b04d61f228623c3fda64d7bfa33740c5de3315740c",
    ),
    (
        "SindarCF-Bold.ttf",
        include_bytes!("../files/SindarCF-Bold.ttf"),
        "181649680c03c76bea36ead99648c27803621a3902a0f939f35c34c345fa7e31",
    ),
    (
        "SindarCF-Italic.ttf",
        include_bytes!("../files/SindarCF-Italic.ttf"),
        "48432d8786fd6d53db02949505c3c02f5e3eddbd42b984a3cd5f12663ac55410",
    ),
    (
        "SindarCF-BoldItalic.ttf",
        include_bytes!("../files/SindarCF-BoldItalic.ttf"),
        "026f7873938f30212d39f6be7547e5e80cb0976bc3827ed2f1e131f969b2489a",
    ),
];
