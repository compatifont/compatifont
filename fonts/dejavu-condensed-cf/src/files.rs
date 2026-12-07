/// The version of the build.
pub const VERSION: &str = "7.05.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "DejaVuCondensedCF-Regular.ttf",
        include_bytes!("../files/DejaVuCondensedCF-Regular.ttf"),
        "0e9938925e922bb7ac0e5cf7303758623ec6cd3d312db8d5a85e8ac52578d14b",
    ),
    (
        "DejaVuCondensedCF-Bold.ttf",
        include_bytes!("../files/DejaVuCondensedCF-Bold.ttf"),
        "82007c4dd52903e13ee0c3c042c8d8074dbbd7e133928f72ace7edfac1f50674",
    ),
];
