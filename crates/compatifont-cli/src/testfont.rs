//! Small TrueType fonts built in memory for the tests, so that no test needs a font file.

use std::path::{Path, PathBuf};

use sha2::{Digest, Sha256};
use write_fonts::FontBuilder;
use write_fonts::tables::cmap::Cmap;
use write_fonts::tables::gasp::{Gasp, GaspRange, GaspRangeBehavior};
use write_fonts::tables::gpos::{
    Class1Record, Class2Record, Gpos, PairPos, PairSet, PairValueRecord, PositionLookup,
    PositionLookupList, ValueRecord,
};
use write_fonts::tables::gsub::{
    Gsub, Ligature, LigatureSet, LigatureSubst, SingleSubst, SubstitutionLookup,
    SubstitutionLookupList,
};
use write_fonts::tables::head::Head;
use write_fonts::tables::hhea::Hhea;
use write_fonts::tables::hmtx::{Hmtx, LongMetric};
use write_fonts::tables::layout::{
    ClassDef, CoverageTable, Feature, FeatureList, FeatureRecord, LangSys, Lookup, LookupFlag,
    Script, ScriptList, ScriptRecord,
};
use write_fonts::tables::math::{
    GlyphAssembly, GlyphPartRecord, Math, MathConstants, MathGlyphConstruction, MathGlyphInfo,
    MathGlyphVariantRecord, MathItalicsCorrectionInfo, MathKern, MathKernInfo, MathKernInfoRecord,
    MathTopAccentAttachment, MathValueRecord, MathVariants, PartFlags,
};
use write_fonts::tables::maxp::Maxp;
use write_fonts::tables::name::{Name, NameRecord};
use write_fonts::tables::os2::{Os2, SelectionFlags};
use write_fonts::tables::post::Post;
use write_fonts::tables::vhea::Vhea;
use write_fonts::tables::vmtx::Vmtx;
use write_fonts::types::{FWord, GlyphId, GlyphId16, NameId, Tag, UfWord};

/// One glyph of a test font after `.notdef`.
#[derive(Clone, Copy, Debug)]
pub struct TestGlyph {
    pub character: Option<char>,
    pub advance: u16,
    /// `xMin`, `yMin`, `xMax`, `yMax` of the glyph's one rectangle; all zero for a glyph
    /// without an outline.
    pub bounds: [i16; 4],
}

/// The parts of a test font. Glyph IDs count from 1 for the first of `glyphs`.
#[derive(Clone, Debug)]
pub struct TestFont {
    pub family: &'static str,
    pub subfamily: &'static str,
    /// The typographic family and subfamily names (name IDs 16 and 17), where they differ from
    /// `family` and `subfamily`.
    pub typographic: Option<(&'static str, &'static str)>,
    pub version: &'static str,
    pub weight: u16,
    pub italic: bool,
    pub units_per_em: u16,
    pub glyphs: Vec<TestGlyph>,
    pub ascender: i16,
    /// `OS/2.sxHeight`, and also `OS/2.xAvgCharWidth`.
    pub x_height: i16,
    /// Pairs of glyph IDs in a `kern` table, with their values.
    pub kern: Vec<(u16, u16, i16)>,
    /// Pairs of glyph IDs in a `GPOS` pair positioning subtable of format 1 under the feature
    /// `kern`, with the first glyph's x advance.
    pub gpos_pairs: Vec<(u16, u16, i16)>,
    /// First glyphs and second glyphs of a format 2 subtable under `kern`, with the first
    /// glyph's x advance for every pair of them.
    pub gpos_classes: Option<(Vec<u16>, Vec<u16>, i16)>,
    /// `gasp` ranges: the largest size and the behavior bits.
    pub gasp: Vec<(u16, u16)>,
    /// `hdmx` records: the size and each glyph's width in pixels, `.notdef` first.
    pub hdmx: Vec<(u8, Vec<u8>)>,
    /// The `yMax` of a one-record `VDMX` table for size 8.
    pub vdmx: Option<i16>,
    /// The `yPels` of every glyph in an `LTSH` table.
    pub ltsh: Option<u8>,
    /// The advance height of every glyph in `vhea` and `vmtx`, with the default vertical
    /// origin of a `VORG` table.
    pub vertical: Option<(u16, i16)>,
    /// A `MATH` table.
    pub math: Option<TestMath>,
    /// A ligature substitution under `liga`: the first and second glyph and the ligature's
    /// glyph.
    pub ligature: Option<[u16; 3]>,
    /// Single substitutions, each under its own feature: the feature, the glyph and its
    /// replacement.
    pub forms: Vec<(&'static [u8; 4], u16, u16)>,
}

/// The values of a test `MATH` table, all for glyph 1 unless said otherwise.
#[derive(Clone, Copy, Debug)]
pub struct TestMath {
    /// The value of some constants, of the least connector overlap, of the italics
    /// correction and top accent attachment, and of the assembly's italics correction.
    pub value: i16,
    /// The advance of the first vertical variant; the second variant is twice as long, and
    /// the assembly's parts take it as their full advance.
    pub variant: u16,
    /// The kern value at the top right corner, below the one correction height.
    pub kern: i16,
}

impl Default for TestMath {
    fn default() -> Self {
        Self {
            value: 50,
            variant: 600,
            kern: 20,
        }
    }
}

impl Default for TestFont {
    fn default() -> Self {
        let glyph = |character, advance, bounds| TestGlyph {
            character: Some(character),
            advance,
            bounds,
        };
        Self {
            family: "Test Sans",
            subfamily: "Regular",
            typographic: None,
            version: "1.000",
            weight: 400,
            italic: false,
            units_per_em: 1000,
            glyphs: vec![
                glyph('A', 600, [20, 0, 580, 700]),
                glyph('V', 600, [20, 0, 580, 700]),
                glyph('a', 500, [40, 0, 460, 500]),
                glyph('\u{301}', 0, [-300, 550, -100, 700]),
                glyph('\u{5D0}', 650, [30, 0, 620, 520]),
            ],
            ascender: 800,
            x_height: 500,
            kern: Vec::new(),
            gpos_pairs: Vec::new(),
            gpos_classes: None,
            gasp: Vec::new(),
            hdmx: Vec::new(),
            vdmx: None,
            ltsh: None,
            vertical: None,
            math: None,
            ligature: None,
            forms: Vec::new(),
        }
    }
}

impl TestFont {
    /// A font with every optional table.
    pub fn full() -> Self {
        Self {
            kern: vec![(1, 2, -80)],
            gpos_pairs: vec![(1, 2, -60)],
            gpos_classes: Some((vec![2], vec![1, 3], -30)),
            gasp: vec![(8, 2), (0xFFFF, 15)],
            hdmx: vec![(9, vec![5, 5, 5, 5, 0, 6])],
            vdmx: Some(7),
            ltsh: Some(1),
            vertical: Some((1000, 880)),
            math: Some(TestMath::default()),
            ..Self::default()
        }
    }

    /// The font's file name, such as `TestSans-Regular.ttf`.
    pub fn file_name(&self) -> String {
        format!("{}-{}.ttf", self.family.replace(' ', ""), self.subfamily)
    }

    /// Writes the font into `folder` and gives its SHA-256.
    pub fn write(&self, folder: &Path) -> String {
        let bytes = self.build();
        std::fs::write(folder.join(self.file_name()), &bytes).unwrap();
        crate::face::hex(&Sha256::digest(&bytes))
    }

    /// A description of the font, without entries, in TOML.
    pub fn description(&self, sha256: &str) -> String {
        format!(
            "format = 1\nfamily_name = \"{family}\"\nversion = \"{version}\"\n\n[[fonts]]\nfilename = \"{file}\"\n\
             subfamily_name = \"{subfamily}\"\nfull_name = \"{family} {subfamily}\"\n\
             post_script_name = \"{postscript}-{subfamily}\"\nweight = {weight}\nstyle = \"{style}\"\nsha256 = \"{sha256}\"\n",
            family = self.family,
            version = self.version,
            file = self.file_name(),
            subfamily = self.subfamily,
            postscript = self.family.replace(' ', ""),
            weight = self.weight,
            style = if self.italic { "italic" } else { "normal" },
        )
    }

    fn glyph_count(&self) -> u16 {
        u16::try_from(self.glyphs.len() + 1).unwrap_or(u16::MAX)
    }

    /// The font's bytes.
    pub fn build(&self) -> Vec<u8> {
        let mut builder = FontBuilder::new();
        self.add_basic_tables(&mut builder);
        let (glyf, loca) = self.glyf_and_loca();
        builder.add_raw(Tag::new(b"glyf"), glyf);
        builder.add_raw(Tag::new(b"loca"), loca);
        if !self.kern.is_empty() {
            builder.add_raw(Tag::new(b"kern"), self.kern_table());
        }
        if !self.gpos_pairs.is_empty() || self.gpos_classes.is_some() {
            builder.add_table(&self.gpos()).expect("GPOS builds");
        }
        if !self.gasp.is_empty() {
            let ranges = self.gasp.iter().map(|&(size, bits)| {
                GaspRange::new(size, GaspRangeBehavior::from_bits_truncate(bits))
            });
            let ranges: Vec<_> = ranges.collect();
            builder
                .add_table(&Gasp::new(
                    1,
                    u16::try_from(ranges.len()).unwrap_or(0),
                    ranges,
                ))
                .expect("gasp builds");
        }
        if !self.hdmx.is_empty() {
            builder.add_raw(Tag::new(b"hdmx"), self.hdmx_table());
        }
        if let Some(y_max) = self.vdmx {
            builder.add_raw(Tag::new(b"VDMX"), vdmx_table(y_max));
        }
        if let Some(pels) = self.ltsh {
            let mut table = words(&[0, self.glyph_count()]);
            table.extend(std::iter::repeat_n(pels, usize::from(self.glyph_count())));
            builder.add_raw(Tag::new(b"LTSH"), table);
        }
        if let Some((advance, origin)) = self.vertical {
            self.add_vertical(&mut builder, advance, origin);
        }
        if let Some(math) = self.math {
            builder.add_table(&math_table(math)).expect("MATH builds");
        }
        if self.ligature.is_some() || !self.forms.is_empty() {
            builder.add_table(&self.gsub()).expect("GSUB builds");
        }
        builder.build()
    }

    fn add_basic_tables(&self, builder: &mut FontBuilder<'_>) {
        let count = self.glyph_count();
        let head = Head {
            units_per_em: self.units_per_em,
            index_to_loc_format: 1,
            ..Head::default()
        };
        let hhea = Hhea::new(
            FWord::new(self.ascender),
            FWord::new(-200),
            FWord::new(0),
            UfWord::new(700),
            FWord::new(0),
            FWord::new(0),
            FWord::new(700),
            1,
            0,
            0,
            count,
        );
        let mut maxp = Maxp::new(count);
        for field in [
            &mut maxp.max_points,
            &mut maxp.max_contours,
            &mut maxp.max_composite_points,
            &mut maxp.max_composite_contours,
            &mut maxp.max_zones,
            &mut maxp.max_twilight_points,
            &mut maxp.max_storage,
            &mut maxp.max_function_defs,
            &mut maxp.max_instruction_defs,
            &mut maxp.max_stack_elements,
            &mut maxp.max_size_of_instructions,
            &mut maxp.max_component_elements,
            &mut maxp.max_component_depth,
        ] {
            *field = Some(4);
        }
        maxp.max_zones = Some(2);
        let os2 = Os2 {
            us_weight_class: self.weight,
            us_width_class: 5,
            fs_selection: if self.italic {
                SelectionFlags::ITALIC
            } else {
                SelectionFlags::REGULAR
            },
            s_typo_ascender: self.ascender,
            s_typo_descender: -200,
            us_win_ascent: 900,
            us_win_descent: 250,
            x_avg_char_width: self.x_height,
            sx_height: Some(self.x_height),
            s_cap_height: Some(700),
            ul_code_page_range_1: Some(1),
            ul_code_page_range_2: Some(0),
            us_default_char: Some(0),
            us_break_char: Some(32),
            us_max_context: Some(2),
            ..Os2::default()
        };
        let post = Post {
            underline_position: FWord::new(-100),
            underline_thickness: FWord::new(50),
            ..Post::default()
        };
        builder
            .add_table(&head)
            .and_then(|b| b.add_table(&hhea))
            .and_then(|b| b.add_table(&maxp))
            .and_then(|b| b.add_table(&os2))
            .and_then(|b| b.add_table(&post))
            .expect("basic tables build");
        self.add_character_tables(builder);
    }

    /// `name`, `cmap` and `hmtx`.
    fn add_character_tables(&self, builder: &mut FontBuilder<'_>) {
        let typographic = self
            .typographic
            .into_iter()
            .flat_map(|(family, subfamily)| [(16, family.to_owned()), (17, subfamily.to_owned())]);
        let names = [
            (1, self.family.to_owned()),
            (2, self.subfamily.to_owned()),
            (4, format!("{} {}", self.family, self.subfamily)),
            (5, format!("Version {}", self.version)),
            (
                6,
                format!("{}-{}", self.family.replace(' ', ""), self.subfamily),
            ),
        ];
        let name = Name::new(
            names
                .into_iter()
                .chain(typographic)
                .map(|(id, text)| NameRecord::new(3, 1, 0x409, NameId::new(id), text.into()))
                .collect(),
        );
        let mappings = self
            .glyphs
            .iter()
            .zip(1u32..)
            .filter_map(|(glyph, id)| Some((glyph.character?, GlyphId::new(id))));
        let cmap = Cmap::from_mappings(mappings).expect("cmap builds");
        let metrics = std::iter::once(LongMetric::new(500, 0))
            .chain(
                self.glyphs
                    .iter()
                    .map(|glyph| LongMetric::new(glyph.advance, glyph.bounds[0])),
            )
            .collect();
        let hmtx = Hmtx::new(metrics, Vec::new());
        builder
            .add_table(&name)
            .and_then(|b| b.add_table(&cmap))
            .and_then(|b| b.add_table(&hmtx))
            .expect("character tables build");
    }

    /// `glyf` with one rectangle for each glyph after an empty `.notdef`, and none for a glyph
    /// whose bounds are all zero, and its long `loca`.
    fn glyf_and_loca(&self) -> (Vec<u8>, Vec<u8>) {
        let mut glyf = Vec::new();
        let mut loca = vec![0u32, 0];
        for glyph in &self.glyphs {
            if glyph.bounds == [0; 4] {
                loca.push(u32::try_from(glyf.len()).unwrap_or(0));
                continue;
            }
            let [x0, y0, x1, y1] = glyph.bounds;
            let mut data = words(&[1]);
            data.extend(signed(&[x0, y0, x1, y1]));
            data.extend(words(&[3, 0]));
            data.extend([1u8; 4]);
            data.extend(signed(&[x0, x1 - x0, 0, x0 - x1]));
            data.extend(signed(&[y0, 0, y1 - y0, 0]));
            glyf.extend(&data);
            loca.push(u32::try_from(glyf.len()).unwrap_or(0));
        }
        (
            glyf,
            loca.iter()
                .flat_map(|offset| offset.to_be_bytes())
                .collect(),
        )
    }

    /// A `kern` table version 0 with one horizontal subtable of format 0.
    fn kern_table(&self) -> Vec<u8> {
        let mut pairs = self.kern.clone();
        pairs.sort_unstable();
        let count = u16::try_from(pairs.len()).unwrap_or(0);
        let mut subtable = words(&[0, 14 + 6 * count, 0x0001, count, 6, 0, 0]);
        for (left, right, value) in pairs {
            subtable.extend(words(&[left, right]));
            subtable.extend(signed(&[value]));
        }
        let mut table = words(&[0, 1]);
        table.extend(subtable);
        table
    }

    fn gpos(&self) -> Gpos {
        let x_advance = |value: i16| ValueRecord::new().with_x_advance(value);
        let mut subtables = Vec::new();
        let mut firsts: Vec<u16> = self.gpos_pairs.iter().map(|pair| pair.0).collect();
        firsts.sort_unstable();
        firsts.dedup();
        if !firsts.is_empty() {
            let sets = firsts
                .iter()
                .map(|&first| {
                    let records = self.gpos_pairs.iter().filter(|pair| pair.0 == first);
                    PairSet::new(
                        records
                            .map(|&(_, second, value)| {
                                PairValueRecord::new(
                                    GlyphId16::new(second),
                                    x_advance(value),
                                    ValueRecord::new(),
                                )
                            })
                            .collect(),
                    )
                })
                .collect();
            let coverage =
                CoverageTable::format_1(firsts.iter().map(|&g| GlyphId16::new(g)).collect());
            subtables.push(PairPos::format_1(coverage, sets));
        }
        if let Some((firsts, seconds, value)) = &self.gpos_classes {
            let coverage =
                CoverageTable::format_1(firsts.iter().map(|&g| GlyphId16::new(g)).collect());
            let class_def = |glyphs: &[u16]| {
                let mut classes = vec![0u16; usize::from(self.glyph_count())];
                for &glyph in glyphs {
                    classes[usize::from(glyph)] = 1;
                }
                ClassDef::format_1(GlyphId16::new(0), classes)
            };
            let row = |second: i16| {
                Class1Record::new(vec![
                    Class2Record::new(x_advance(0), ValueRecord::new()),
                    Class2Record::new(x_advance(second), ValueRecord::new()),
                ])
            };
            subtables.push(PairPos::format_2(
                coverage,
                class_def(firsts),
                class_def(seconds),
                vec![row(0), row(*value)],
            ));
        }
        let lookups = PositionLookupList::new(vec![PositionLookup::Pair(Lookup::new(
            LookupFlag::empty(),
            subtables,
        ))]);
        let features = FeatureList::new(vec![FeatureRecord::new(
            Tag::new(b"kern"),
            Feature::new(None, vec![0]),
        )]);
        Gpos::new(script_list(1), features, lookups)
    }

    /// A `GSUB` table with the ligature of `self.ligature` under `liga`, then each single
    /// substitution of `self.forms` under its own feature.
    fn gsub(&self) -> Gsub {
        let glyphs = |ids: &[u16]| ids.iter().map(|&id| GlyphId16::new(id)).collect::<Vec<_>>();
        let mut lookups = Vec::new();
        let mut tags = Vec::new();
        if let Some([first, second, ligature]) = self.ligature {
            let set = LigatureSet::new(vec![Ligature::new(
                GlyphId16::new(ligature),
                glyphs(&[second]),
            )]);
            let subtable =
                LigatureSubst::format_1(CoverageTable::format_1(glyphs(&[first])), vec![set]);
            lookups.push(SubstitutionLookup::Ligature(Lookup::new(
                LookupFlag::empty(),
                vec![subtable],
            )));
            tags.push(*b"liga");
        }
        for &(tag, glyph, replacement) in &self.forms {
            let subtable = SingleSubst::format_2(
                CoverageTable::format_1(glyphs(&[glyph])),
                glyphs(&[replacement]),
            );
            lookups.push(SubstitutionLookup::Single(Lookup::new(
                LookupFlag::empty(),
                vec![subtable],
            )));
            tags.push(*tag);
        }
        let features = FeatureList::new(
            tags.iter()
                .zip(0u16..)
                .map(|(tag, index)| {
                    FeatureRecord::new(Tag::new(tag), Feature::new(None, vec![index]))
                })
                .collect(),
        );
        let count = u16::try_from(tags.len()).unwrap_or(0);
        Gsub::new(
            script_list(count),
            features,
            SubstitutionLookupList::new(lookups),
        )
    }

    /// An `hdmx` table version 0 with the records of `self.hdmx`.
    fn hdmx_table(&self) -> Vec<u8> {
        let size = (2 + usize::from(self.glyph_count())).next_multiple_of(4);
        let mut table = words(&[0, u16::try_from(self.hdmx.len()).unwrap_or(0)]);
        table.extend(u32::try_from(size).unwrap_or(0).to_be_bytes());
        for (pixel_size, widths) in &self.hdmx {
            let mut record = vec![*pixel_size, widths.iter().copied().max().unwrap_or(0)];
            record.extend(widths);
            record.resize(size, 0);
            table.extend(record);
        }
        table
    }

    fn add_vertical(&self, builder: &mut FontBuilder<'_>, advance: u16, origin: i16) {
        let count = self.glyph_count();
        let half = i16::try_from(advance / 2).unwrap_or(i16::MAX);
        let vhea = Vhea::new(
            FWord::new(half),
            FWord::new(-half),
            FWord::new(0),
            UfWord::new(advance),
            FWord::new(0),
            FWord::new(0),
            FWord::new(0),
            0,
            1,
            0,
            count,
        );
        let vmtx = Vmtx::new(
            (0..count).map(|_| LongMetric::new(advance, 0)).collect(),
            Vec::new(),
        );
        builder
            .add_table(&vhea)
            .and_then(|b| b.add_table(&vmtx))
            .expect("vertical tables build");
        let mut vorg = words(&[1, 0]);
        vorg.extend(signed(&[origin]));
        vorg.extend(words(&[1, 1]));
        vorg.extend(signed(&[origin - 20]));
        builder.add_raw(Tag::new(b"VORG"), vorg);
    }
}

/// A script list for `DFLT`, `latn` and `math`, each with the features `0..features`.
fn script_list(features: u16) -> ScriptList {
    let lang_sys = LangSys::new((0..features).collect());
    let script = |tag: &[u8; 4]| {
        ScriptRecord::new(
            Tag::new(tag),
            Script::new(Some(lang_sys.clone()), Vec::new()),
        )
    };
    ScriptList::new(vec![script(b"DFLT"), script(b"latn"), script(b"math")])
}

/// A `MATH` table with the values of `math`, for glyph 1: a vertical construction of two
/// variants and an assembly of two parts, the second an extender; and a horizontal
/// construction of one variant for glyph 2.
fn math_table(math: TestMath) -> Math {
    let record = |value: i16| MathValueRecord::new(FWord::new(value), None);
    let one = || CoverageTable::format_1(vec![GlyphId16::new(1)]);
    let constants = MathConstants {
        script_percent_scale_down: math.value,
        math_leading: record(math.value),
        axis_height: record(math.value),
        radical_degree_bottom_raise_percent: math.value,
        ..MathConstants::default()
    };
    let kern = MathKern::new(vec![record(math.value)], vec![record(math.kern), record(0)]);
    let info = MathGlyphInfo::new(
        Some(MathItalicsCorrectionInfo::new(
            one(),
            vec![record(math.value)],
        )),
        Some(MathTopAccentAttachment::new(
            one(),
            vec![record(math.value)],
        )),
        Some(one()),
        Some(MathKernInfo::new(
            one(),
            vec![MathKernInfoRecord::new(Some(kern), None, None, None)],
        )),
    );
    let variant = |glyph: u16, advance: u16| {
        MathGlyphVariantRecord::new(GlyphId16::new(glyph), UfWord::new(advance))
    };
    let part = |glyph: u16, flags: PartFlags| {
        let half = UfWord::new(math.variant / 2);
        GlyphPartRecord::new(
            GlyphId16::new(glyph),
            half,
            half,
            UfWord::new(math.variant),
            flags,
        )
    };
    let assembly = GlyphAssembly::new(
        record(math.value),
        vec![
            part(1, PartFlags::empty()),
            part(2, PartFlags::EXTENDER_FLAG),
        ],
    );
    let vertical = MathGlyphConstruction::new(
        Some(assembly),
        vec![variant(1, math.variant), variant(2, math.variant * 2)],
    );
    let horizontal = MathGlyphConstruction::new(None, vec![variant(2, math.variant)]);
    let variants = MathVariants::new(
        UfWord::new(u16::try_from(math.value).unwrap_or(0)),
        Some(one()),
        Some(CoverageTable::format_1(vec![GlyphId16::new(2)])),
        vec![vertical],
        vec![horizontal],
    );
    Math::new(constants, info, variants)
}

/// An entry of a description in TOML, with its items as `"name" = result` lines.
pub fn entry(family: &str, basis: &str, reference: &str, items: &str) -> String {
    let version = if basis == "check" {
        "version = \"1.000\"\n"
    } else {
        ""
    };
    format!(
        "\n[[compatible_with]]\nfamily_name = \"{family}\"\n{version}basis = \"{basis}\"\nreference = \"{reference}\"\n\
         subfamilies = {{ Regular = \"Regular\" }}\n\n[compatible_with.items]\n{items}"
    )
}

/// A new empty folder for one test, inside the build folder.
pub fn folder(test: &str) -> PathBuf {
    let path = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../target/test-folders")
        .join(format!("{}-{test}", std::process::id()));
    std::fs::create_dir_all(&path).unwrap();
    path
}

/// A `VDMX` table version 1 with one ratio for every aspect and one entry for size 8.
fn vdmx_table(y_max: i16) -> Vec<u8> {
    let mut table = words(&[1, 1, 1]);
    table.extend([0u8, 0, 0, 0]);
    table.extend(words(&[12]));
    table.extend(words(&[1]));
    table.extend([8u8, 8]);
    table.extend(words(&[8]));
    table.extend(signed(&[y_max, -2]));
    table
}

fn words(values: &[u16]) -> Vec<u8> {
    values
        .iter()
        .flat_map(|value| value.to_be_bytes())
        .collect()
}

fn signed(values: &[i16]) -> Vec<u8> {
    values
        .iter()
        .flat_map(|value| value.to_be_bytes())
        .collect()
}
