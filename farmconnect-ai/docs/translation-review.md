# Native Speaker Translation Review Checklist

Machine-assisted translations are used in this prototype. Before field deployment with farmers and workers in Dakshina Kannada / Sullia, native speakers should review:

- [ ] **Kannada (`kn.json` & DB `name_kn`):** Confirm spoken-register Sullia/coastal agricultural phrasing (e.g., ಅಡಿಕೆ ಕೊಯ್ಲು, ಭತ್ತ ನಾಟಿ, ಕಳೆ ಕೀಳುವುದು) is natural for non-literate listeners.
- [ ] **Kannada Voice Prompts:** Test `kn-IN` TTS pronunciation of `₹` amounts, village names (ಬೆಳ್ಳಾರೆ, ಗುತ್ತಿಗಾರು, ಪಂಜ), and error prompts.
- [ ] **Hindi (`hi.json` & DB `name_hi`):** Verify simple everyday Hindi words rather than formal Sanskritized terms.
- [ ] **Tulu (`tcy`, optional future file):** Validate Kannada-script Tulu terms with local Tulu speakers in Sullia/Puttur.
- [ ] **Safety Notes:** Confirm pesticide spraying, electric pump, and areca-palm climbing safety instructions are crystal clear when read aloud.
