/// The version of the build.
pub const VERSION: &str = "6.27.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CelebornCF-Regular.ttf",
        include_bytes!("../files/CelebornCF-Regular.ttf"),
        "b7d0611afcb95ee2ac96887da5219e5d6a4042e3724ba6cf6f133d1bb749c9a2",
    ),
    (
        "CelebornCF-Bold.ttf",
        include_bytes!("../files/CelebornCF-Bold.ttf"),
        "e73343b9eafe9f88cd8735c3b0e484edcebfb1454486b25ca861762c4ff4c9cb",
    ),
    (
        "CelebornCF-Italic.ttf",
        include_bytes!("../files/CelebornCF-Italic.ttf"),
        "02566c493bf5e5bad772a7a447487df6bbda5271622427f8c5ac2b9ddc5c21ba",
    ),
    (
        "CelebornCF-BoldItalic.ttf",
        include_bytes!("../files/CelebornCF-BoldItalic.ttf"),
        "25ddf291be91ce8c8ef9bc80d2cd598944714b8b577544aa87695e710d088f0d",
    ),
];
