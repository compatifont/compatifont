/// The version of the build.
pub const VERSION: &str = "7.05.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "TulkasCF-Regular.ttf",
        include_bytes!("../files/TulkasCF-Regular.ttf"),
        "c00c0a9e3fc55c650bfed0c79b69c6ff96b0fe69b533a937c80876bdc523f2a3",
    ),
    (
        "TulkasCF-Bold.ttf",
        include_bytes!("../files/TulkasCF-Bold.ttf"),
        "605c552d5723c21f1078c373ee647da029ac61cab93110bfc9184630c07519e8",
    ),
];
