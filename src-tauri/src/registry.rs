//! Parameter registry (PLAN.md §3b): every tunable value is declared once in
//! `registry/params.toml`. This module parses and validates that file and
//! normalises incoming values (clamping, type coercion) so that presets and
//! state files are safe to hand-edit.

use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::{BTreeMap, HashSet};

pub const REGISTRY_TOML: &str = include_str!(concat!(env!("OUT_DIR"), "/registry.toml")); // registry/params.toml + readers/*/params.toml (build.rs)
/// Graphics tiers (registry/graphics.toml): `render.quality` options, each a
/// full set of `render.*` lever values.
pub const GRAPHICS_TOML: &str = include_str!("../../registry/graphics.toml");
pub const QUALITY: &str = "render.quality";
pub const CUSTOM: &str = "custom";

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
pub enum ParamType {
    Float,
    Int,
    Bool,
    Enum,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Group {
    pub id: String,
    pub label: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ParamDef {
    pub id: String,
    pub label: String,
    pub group: String,
    pub scope: String,
    #[serde(rename = "type")]
    pub ty: ParamType,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub min: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub max: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub step: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub options: Option<Vec<String>>,
    pub default: toml::Value,
    #[serde(default)]
    pub unit: String,
    #[serde(default = "yes")]
    pub preset: bool,
}

fn yes() -> bool {
    true
}

#[derive(Debug, Deserialize)]
struct RegistryFile {
    group: Vec<Group>,
    param: Vec<ParamDef>,
}

#[derive(Debug, Clone, Serialize)]
pub struct Registry {
    pub groups: Vec<Group>,
    pub params: Vec<ParamDef>,
    #[serde(skip)]
    index: BTreeMap<String, usize>,
    /// Graphics tier name -> lever values (normalised).
    pub tiers: BTreeMap<String, BTreeMap<String, Value>>,
}

impl Registry {
    pub fn load() -> Result<Self, String> {
        Self::parse(REGISTRY_TOML)?.with_tiers(GRAPHICS_TOML)
    }

    /// Attach the graphics tiers: each a `render.quality` option (other than
    /// custom) naming the same set of known levers.
    pub fn with_tiers(mut self, src: &str) -> Result<Self, String> {
        let file: toml::Table = toml::from_str(src).map_err(|e| format!("graphics.toml: {e}"))?;
        let opts = self.get(QUALITY).and_then(|d| d.options.clone()).ok_or(format!("graphics.toml: no {QUALITY} enum"))?;
        let tiers = file.get("tier").and_then(|t| t.as_table()).ok_or("graphics.toml: no [tier.*] tables")?;
        for (name, t) in tiers {
            if name == CUSTOM || !opts.contains(name) {
                return Err(format!("graphics.toml: tier {name} is not a {QUALITY} option"));
            }
            let t = t.as_table().ok_or(format!("graphics.toml: tier {name} is not a table"))?;
            let mut vals = BTreeMap::new();
            for (id, v) in t.iter().filter(|(k, _)| *k != "label") {
                let json = serde_json::to_value(v).map_err(|e| e.to_string())?;
                let nv = self.normalize(id, &json).ok_or(format!("graphics.toml: {name}: bad lever {id}"))?;
                vals.insert(id.clone(), nv);
            }
            if let Some(first) = self.tiers.values().next() {
                if first.keys().ne(vals.keys()) {
                    return Err(format!("graphics.toml: tier {name} names different levers"));
                }
            }
            self.tiers.insert(name.clone(), vals);
        }
        for o in opts.iter().filter(|o| *o != CUSTOM) {
            if !self.tiers.contains_key(o) {
                return Err(format!("graphics.toml: no tier for {QUALITY} option {o}"));
            }
        }
        Ok(self)
    }

    pub fn parse(src: &str) -> Result<Self, String> {
        let file: RegistryFile = toml::from_str(src).map_err(|e| format!("params.toml: {e}"))?;
        let groups: HashSet<&str> = file.group.iter().map(|g| g.id.as_str()).collect();
        let mut index = BTreeMap::new();
        for (i, p) in file.param.iter().enumerate() {
            if index.insert(p.id.clone(), i).is_some() {
                return Err(format!("duplicate parameter id {}", p.id));
            }
            if !groups.contains(p.group.as_str()) {
                return Err(format!("{}: unknown group {}", p.id, p.group));
            }
            if !p.id.chars().all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '.' || c == '_') {
                return Err(format!("{}: ids are lowercase ascii, digits, '.' and '_'", p.id));
            }
            match p.ty {
                ParamType::Float | ParamType::Int => {
                    let (Some(min), Some(max)) = (p.min, p.max) else {
                        return Err(format!("{}: numeric params need min and max", p.id));
                    };
                    let d = p.default.as_float().or(p.default.as_integer().map(|i| i as f64));
                    match d {
                        Some(d) if d >= min && d <= max => {}
                        _ => return Err(format!("{}: default outside [{min}, {max}]", p.id)),
                    }
                }
                ParamType::Bool => {
                    if p.default.as_bool().is_none() {
                        return Err(format!("{}: bool default must be true/false", p.id));
                    }
                }
                ParamType::Enum => {
                    let opts = p.options.as_ref().ok_or(format!("{}: enum needs options", p.id))?;
                    let d = p.default.as_str().unwrap_or_default();
                    if !opts.iter().any(|o| o == d) {
                        return Err(format!("{}: default not among options", p.id));
                    }
                }
            }
        }
        Ok(Registry { groups: file.group, params: file.param, index, tiers: BTreeMap::new() })
    }

    pub fn get(&self, id: &str) -> Option<&ParamDef> {
        self.index.get(id).map(|&i| &self.params[i])
    }

    pub fn default_value(&self, def: &ParamDef) -> Value {
        match def.ty {
            ParamType::Float => Value::from(def.default.as_float().unwrap_or_else(|| def.default.as_integer().unwrap_or(0) as f64)),
            ParamType::Int => Value::from(def.default.as_integer().unwrap_or_else(|| def.default.as_float().unwrap_or(0.0) as i64)),
            ParamType::Bool => Value::from(def.default.as_bool().unwrap_or(false)),
            ParamType::Enum => Value::from(def.default.as_str().unwrap_or_default()),
        }
    }

    pub fn defaults(&self) -> BTreeMap<String, Value> {
        self.params.iter().map(|p| (p.id.clone(), self.default_value(p))).collect()
    }

    /// Coerce and clamp a value for `id`. Returns None for unknown ids or
    /// values that cannot be interpreted.
    pub fn normalize(&self, id: &str, v: &Value) -> Option<Value> {
        let def = self.get(id)?;
        match def.ty {
            ParamType::Float => {
                let x = v.as_f64().or_else(|| v.as_str().and_then(|s| s.parse().ok()))?;
                if !x.is_finite() {
                    return None;
                }
                Some(Value::from(x.clamp(def.min?, def.max?)))
            }
            ParamType::Int => {
                let x = v.as_f64().or_else(|| v.as_str().and_then(|s| s.parse().ok()))?;
                if !x.is_finite() {
                    return None;
                }
                Some(Value::from((x.round()).clamp(def.min?, def.max?) as i64))
            }
            ParamType::Bool => match v {
                Value::Bool(b) => Some(Value::from(*b)),
                Value::Number(n) => Some(Value::from(n.as_f64()? != 0.0)),
                Value::String(s) => match s.as_str() {
                    "true" | "1" | "on" => Some(Value::from(true)),
                    "false" | "0" | "off" => Some(Value::from(false)),
                    _ => None,
                },
                _ => None,
            },
            ParamType::Enum => {
                let s = match v {
                    Value::String(s) => s.clone(),
                    Value::Number(n) => n.to_string(),
                    _ => return None,
                };
                def.options.as_ref()?.iter().find(|o| **o == s).map(|o| Value::from(o.clone()))
            }
        }
    }

    /// Faces that have at least one parameter of their own.
    pub fn face_scopes(&self) -> Vec<String> {
        let mut v: Vec<String> = self.params.iter().map(|p| p.scope.clone()).filter(|s| s != "global").collect();
        v.sort();
        v.dedup();
        v
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn defaults_are_the_default_tier() {
        let r = Registry::load().expect("registry parses");
        let d = r.defaults();
        let tier = d[QUALITY].as_str().unwrap().to_string();
        for (id, v) in &r.tiers[&tier] {
            assert_eq!(d.get(id), Some(v), "{id}: default differs from the {tier} tier");
        }
        assert_eq!(tier, "ultra");
    }

    #[test]
    fn tiers_reject_unknown_levers() {
        let r = Registry::parse(REGISTRY_TOML).unwrap();
        let bad = GRAPHICS_TOML.replacen("\"render.max_fps\" = 30", "\"render.nope\" = 30", 1);
        assert!(r.with_tiers(&bad).is_err());
    }

    #[test]
    fn shipped_registry_is_valid() {
        let r = Registry::load().expect("registry parses");
        assert!(r.params.len() > 10);
        assert!(r.get("scale.viewing_distance_m").is_some());
        assert!(r.face_scopes().contains(&"debug".to_string()));
    }

    #[test]
    fn normalize_clamps_and_coerces() {
        let r = Registry::load().unwrap();
        assert_eq!(r.normalize("ground.luma", &Value::from(5.0)), Some(Value::from(0.08)));
        assert_eq!(r.normalize("ground.luma", &Value::from("0.01")), Some(Value::from(0.01)));
        assert_eq!(r.normalize("type.weight_regular", &Value::from(433.4)), Some(Value::from(433)));
        assert_eq!(r.normalize("system.lan_panel", &Value::from("on")), Some(Value::from(true)));
        assert_eq!(r.normalize("light.output_bits", &Value::from(8)), Some(Value::from("8")));
        assert_eq!(r.normalize("light.output_bits", &Value::from("12")), None);
        assert_eq!(r.normalize("no.such", &Value::from(1)), None);
    }

    #[test]
    fn rejects_bad_registry() {
        let bad = r#"
[[group]]
id = "g"
label = "G"
[[param]]
id = "a.b"
label = "x"
group = "g"
scope = "global"
type = "float"
min = 0.0
max = 1.0
default = 2.0
"#;
        assert!(Registry::parse(bad).unwrap_err().contains("default outside"));
    }
}
