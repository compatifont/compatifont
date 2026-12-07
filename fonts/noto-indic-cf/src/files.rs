/// The version of the build.
pub const VERSION: &str = "1.46.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "NotoIndicCF-Regular.ttf",
        include_bytes!("../files/NotoIndicCF-Regular.ttf"),
        "e3cda7ae75ee5b1a6fb068dde5c7b16d2930b83f5d3fa12cfddb4a6bb7f8d9fd",
    ),
    (
        "NotoIndicCF-Bold.ttf",
        include_bytes!("../files/NotoIndicCF-Bold.ttf"),
        "ed59c238eef5ef42758df8e8b35cf885f7804ee63563fc3def6fa24b7e3ab577",
    ),
];
