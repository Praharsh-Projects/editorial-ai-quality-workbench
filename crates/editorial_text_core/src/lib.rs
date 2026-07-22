use serde::{Deserialize, Serialize};
use thiserror::Error;
use unicode_normalization::UnicodeNormalization;
use unicode_segmentation::UnicodeSegmentation;

const MAX_INPUT_CHARS: usize = 100_000;

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct AnalysisRequest {
    pub text: String,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct TextAnalysis {
    pub normalized: String,
    pub sentences: Vec<String>,
    pub token_count: usize,
    pub swedish_marker_count: usize,
}

#[derive(Debug, Error, PartialEq, Eq)]
pub enum TextError {
    #[error("text must not be empty")]
    Empty,
    #[error("text exceeds the {MAX_INPUT_CHARS} character limit")]
    TooLong,
}

pub fn analyze_text(text: &str) -> Result<TextAnalysis, TextError> {
    let nfc = text.nfc().collect::<String>();
    let trimmed = nfc.trim();
    if trimmed.is_empty() {
        return Err(TextError::Empty);
    }
    if trimmed.chars().count() > MAX_INPUT_CHARS {
        return Err(TextError::TooLong);
    }

    let normalized = normalize_for_retrieval(trimmed);
    let sentences = segment_sentences(trimmed);
    let token_count = UnicodeSegmentation::unicode_words(trimmed).count();
    let swedish_marker_count = trimmed
        .chars()
        .filter(|character| matches!(character, 'å' | 'ä' | 'ö' | 'Å' | 'Ä' | 'Ö'))
        .count();

    Ok(TextAnalysis {
        normalized,
        sentences,
        token_count,
        swedish_marker_count,
    })
}

pub fn normalize_for_retrieval(text: &str) -> String {
    let mut normalized = String::with_capacity(text.len());
    let mut previous_was_space = true;

    for character in text.nfkc().flat_map(char::to_lowercase) {
        if character.is_alphanumeric() {
            normalized.push(character);
            previous_was_space = false;
        } else if !previous_was_space {
            normalized.push(' ');
            previous_was_space = true;
        }
    }

    normalized.trim().to_owned()
}

pub fn segment_sentences(text: &str) -> Vec<String> {
    let mut sentences = Vec::new();
    let mut current = String::new();
    let mut characters = text.chars().peekable();

    while let Some(character) = characters.next() {
        current.push(character);
        let decimal_or_time_separator = character == '.'
            && current
                .chars()
                .rev()
                .nth(1)
                .is_some_and(|previous| previous.is_ascii_digit())
            && characters.peek().is_some_and(|next| next.is_ascii_digit());
        if matches!(character, '.' | '!' | '?' | '\n') && !decimal_or_time_separator {
            let sentence = current.trim();
            if !sentence.is_empty() {
                sentences.push(sentence.to_owned());
            }
            current.clear();
        }
    }

    let trailing = current.trim();
    if !trailing.is_empty() {
        sentences.push(trailing.to_owned());
    }
    sentences
}

#[cfg(test)]
mod tests {
    use super::*;
    use pretty_assertions::assert_eq;

    #[test]
    fn preserves_swedish_characters_while_normalizing_case() {
        let result = analyze_text("Örebro öppnar en ny återvinningscentral.").unwrap();
        assert_eq!(result.normalized, "örebro öppnar en ny återvinningscentral");
        assert_eq!(result.swedish_marker_count, 3);
    }

    #[test]
    fn composes_decomposed_unicode_before_analysis() {
        let result = analyze_text("Sjo\u{308}fart och miljo\u{308}.").unwrap();
        assert_eq!(result.normalized, "sjöfart och miljö");
        assert_eq!(result.swedish_marker_count, 2);
    }

    #[test]
    fn folds_punctuation_and_whitespace_for_retrieval() {
        assert_eq!(
            normalize_for_retrieval("  Nyhet:  AI--sökning! "),
            "nyhet ai sökning"
        );
    }

    #[test]
    fn segments_sentence_endings_and_trailing_text() {
        assert_eq!(
            segment_sentences("Första meningen. Andra frågan? Sista delen"),
            vec!["Första meningen.", "Andra frågan?", "Sista delen"]
        );
    }

    #[test]
    fn does_not_split_times_or_decimal_numbers() {
        assert_eq!(
            segment_sentences("Tåget går 07.30. Värdet är 2.5 procent."),
            vec!["Tåget går 07.30.", "Värdet är 2.5 procent."]
        );
    }

    #[test]
    fn counts_unicode_words() {
        let result = analyze_text("Västerhamn vann med 2-1!").unwrap();
        assert_eq!(result.token_count, 5);
    }

    #[test]
    fn rejects_empty_input() {
        assert_eq!(analyze_text(" \n ").unwrap_err(), TextError::Empty);
    }

    #[test]
    fn rejects_oversized_input() {
        let text = "a".repeat(MAX_INPUT_CHARS + 1);
        assert_eq!(analyze_text(&text).unwrap_err(), TextError::TooLong);
    }
}
