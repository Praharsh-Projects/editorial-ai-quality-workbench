use std::io::{self, Read};

use editorial_text_core::{AnalysisRequest, analyze_text};

fn main() {
    if let Err(error) = run() {
        eprintln!("{error}");
        std::process::exit(2);
    }
}

fn run() -> Result<(), Box<dyn std::error::Error>> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;
    let request: AnalysisRequest = serde_json::from_str(&input)?;
    let response = analyze_text(&request.text)?;
    serde_json::to_writer(io::stdout().lock(), &response)?;
    Ok(())
}
