# Taqlil recordings in the correction app (2026-12-10)

**Why.** Two trainings did not teach the model taqlil from whole recitations (2026-12-09: the final layer prefers
taqlil on about as many of al-Minshawy's Hafs words as of al-Jazaery's Warsh ones). What it lacks is the same voice
saying the same word both ways. The user's decision (2026-12-10): ask the reciters for it in the review app.

**What.** A fifth job, «تسجيل كلمات التقليل» (Warsh only for now): 40 short ayahs (at most 12 words) chosen by
`tools/taqlil_recording.py` to cover the commonest taqlil words (الدنيا، موسى، النار، الكافرين، رأى، القربى…), 47 taqlil
words in all, written to `app/public/content/warsh/taqlil.json`. Each ayah is recorded twice: with taqlil, as the
reciter reads Warsh; and with a plain fath on the marked words only (Hafs's way), the rest in Warsh.

**How it is kept.** As every recording: only with the consent to training and testing, in R2 under the person
(kind `taqlil`, item `<ayah>/taqlil` or `<ayah>/fath`, a new take replacing the old), the answer `taqlil` pointing to
it; deleted with «حذف تسجيلاتي». Optional: a few ayahs are already useful.

**Next.** When takes come in: export them, cut nothing (one ayah per take), label each take's marked words E (taqlil)
or A (fath), and train or check against them.
