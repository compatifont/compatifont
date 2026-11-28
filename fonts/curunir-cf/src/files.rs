/// The version of the build.
pub const VERSION: &str = "6.95.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CurunirCF-Regular.ttf",
        include_bytes!("../files/CurunirCF-Regular.ttf"),
        "45e76ea552ee3df7009e8a50e59a16ed3e5634ac5697d0662497225308a9cfae",
    ),
    (
        "CurunirCF-Bold.ttf",
        include_bytes!("../files/CurunirCF-Bold.ttf"),
        "31aeff6eb44c2c1361bfb55fff01c3ac1f50fbbe1308a9f02a2cc2e39f59b183",
    ),
    (
        "CurunirCF-Italic.ttf",
        include_bytes!("../files/CurunirCF-Italic.ttf"),
        "f9aff8692ca26f9c03bf6dfecea0bf9dddd96902c817af842ddad0510d8abea5",
    ),
    (
        "CurunirCF-BoldItalic.ttf",
        include_bytes!("../files/CurunirCF-BoldItalic.ttf"),
        "3e28c9d51f24718e958dc8e46189b27bff1654267f5fcf3fe5f8fe8e9ba6c262",
    ),
];
