/// The version of the build.
pub const VERSION: &str = "5.15.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ComicReliefCF-Regular.ttf",
        include_bytes!("../files/ComicReliefCF-Regular.ttf"),
        "4a85fa65fc3259168d7279688cac7d06a8134d6c1e69c85b97c5fd950a7d55fa",
    ),
    (
        "ComicReliefCF-Bold.ttf",
        include_bytes!("../files/ComicReliefCF-Bold.ttf"),
        "95ecf5421a34b3066692688e19094e04d4b2ba27b25be05b177aa99d5e245c5d",
    ),
    (
        "ComicReliefCF-Italic.ttf",
        include_bytes!("../files/ComicReliefCF-Italic.ttf"),
        "35dce45e3dff354aa6c23e12566e2904c26a3666ff62b1887c803ced5c5b16a6",
    ),
    (
        "ComicReliefCF-BoldItalic.ttf",
        include_bytes!("../files/ComicReliefCF-BoldItalic.ttf"),
        "118ef074b8ed03dfe2140df82f8fed0a0eb3a28722cdcd807a3f0a3d76cb4d92",
    ),
];
