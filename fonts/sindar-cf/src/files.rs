/// The version of the build.
pub const VERSION: &str = "5.71.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "SindarCF-Regular.ttf",
        include_bytes!("../files/SindarCF-Regular.ttf"),
        "c0bae58d598549d07b029835809953ffecf7226cc4d8928b1e4e1981af3bc56a",
    ),
    (
        "SindarCF-Bold.ttf",
        include_bytes!("../files/SindarCF-Bold.ttf"),
        "46843c921795583724c99b37a6bebee6c1577892905b5c00046c15fa0ad18f5f",
    ),
    (
        "SindarCF-Italic.ttf",
        include_bytes!("../files/SindarCF-Italic.ttf"),
        "ecca03e735f161eb76d02681c30f730117443bfbb490a696888afaa7c52ad9a7",
    ),
    (
        "SindarCF-BoldItalic.ttf",
        include_bytes!("../files/SindarCF-BoldItalic.ttf"),
        "0d3a67fdc8f31113d154112e527af1ff1f315c182421de8c211bc2cf6646f40d",
    ),
];
