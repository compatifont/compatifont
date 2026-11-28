/// The version of the build.
pub const VERSION: &str = "5.71.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "SindarCF-Regular.ttf",
        include_bytes!("../files/SindarCF-Regular.ttf"),
        "5a2c24aa8f40742750d4c13b74448fc6a3e0d4efa6186d87b093acd2701137e9",
    ),
    (
        "SindarCF-Bold.ttf",
        include_bytes!("../files/SindarCF-Bold.ttf"),
        "9c41327e334fc0d6eddd4dae11f5fea712c3988431edf9a1f6b499ffa760976a",
    ),
    (
        "SindarCF-Italic.ttf",
        include_bytes!("../files/SindarCF-Italic.ttf"),
        "58c71126d4402a3cb5fa6f2f37f5737a800bb14d1b7653843ee3e16fa58e8b6f",
    ),
    (
        "SindarCF-BoldItalic.ttf",
        include_bytes!("../files/SindarCF-BoldItalic.ttf"),
        "a54ae5192910c81e86809700a8c4bac23d6d11774be07c541eda88d69ee93fb5",
    ),
];
