/// The version of the build.
pub const VERSION: &str = "5.71.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "SindarCF-Regular.ttf",
        include_bytes!("../files/SindarCF-Regular.ttf"),
        "e8427052091d69f9d2c15c503434d1c6b2940428f4c52dbcc37116edb42020eb",
    ),
    (
        "SindarCF-Bold.ttf",
        include_bytes!("../files/SindarCF-Bold.ttf"),
        "3df6f739fb2690d2aa808cb32d5258da7c4dd4a43332bcc12068495fd8844b54",
    ),
    (
        "SindarCF-Italic.ttf",
        include_bytes!("../files/SindarCF-Italic.ttf"),
        "c1a4c7e95dcf8a1dfbed3a54d761939691fa0a832da8c45111eb8a6680fd1c30",
    ),
    (
        "SindarCF-BoldItalic.ttf",
        include_bytes!("../files/SindarCF-BoldItalic.ttf"),
        "9e012ed5985f093c5c87f9d86ad3c59d717146dabb8e2a6bd80212ac3804bc05",
    ),
];
