# Known Limitations (BCS586 Prototype)

1. **Profile Accuracy:** Match quality depends directly on accurate worker skill, experience, and availability entries.
2. **Rule-Based Prototype:** Uses transparent weighted rules—it does not predict actual hiring success, punctuality, or crop yield; ML-based ranking is future work.
3. **Phone Verification Scope:** OTP verification confirms phone number reachability only; it does **not** prove agricultural skill, driving licence validity, or legal identity.
4. **External Services:** Straight-line Haversine distance approximates road travel; Open-Meteo weather forecasts require internet connectivity (offline mode shows graceful fallback).
5. **Payments:** No live UPI/bank payment gateway is integrated; cash/UPI settlements are recorded manually for transparency.
6. **Simulated Demo Data:** Pre-loaded Sullia/Dakshina Kannada workers, farmers, equipment providers, and jobs are simulated (`is_simulated = true`) and labelled `"Demo data"`.
7. **Browser Voice Support:** Web Speech API availability varies by mobile browser; Tulu lacks native browser STT/TTS and falls back to Kannada (`kn-IN`).
