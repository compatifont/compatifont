/// The version of the build.
pub const VERSION: &str = "6.95.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CurunirCF-Regular.ttf",
        include_bytes!("../files/CurunirCF-Regular.ttf"),
        "8bcefd85f58112d411be8a6d3bb7076d4b355b606a3ec6a6de2c3f53fc0315f1",
    ),
    (
        "CurunirCF-Bold.ttf",
        include_bytes!("../files/CurunirCF-Bold.ttf"),
        "a1a28fef05adc797259f558c1325eb38cfe7ce9c207190a875b3b150aaf37eab",
    ),
    (
        "CurunirCF-Italic.ttf",
        include_bytes!("../files/CurunirCF-Italic.ttf"),
        "82667095193a516b677543f4cc0de638c6f3833d7bc4686e2ceab97c0da44b1e",
    ),
    (
        "CurunirCF-BoldItalic.ttf",
        include_bytes!("../files/CurunirCF-BoldItalic.ttf"),
        "d83527bbbfa7d08e67ffab9b4a39a0f86dca5e6609d531fc30c07bec623ffe7d",
    ),
];
