# Draft: to Tilawa's author (yazinsai)

For the user to send, by the channel they choose (a GitHub issue on yazinsai/tilawa is public; a private message or
email is not). Add your name and contact only if you wish. Status: **not sent**: on 2026-12-03 the user decided not to send it (hard to reach); we rebuild a trainable
checkpoint ourselves (step 0 task 0.6). Kept for the record.

---

Subject: Fine-tuning Tilawa v2 for the Warsh and Qalun riwayat

Assalamu alaykum,

Thank you for Tilawa: it's an excellent engine, and its clear licensing (MIT code, CC BY 4.0 weights, a documented
licence firewall for the training data) is what makes this request possible.

I'm working on bringing Tilawa's approach to the riwayat of Warsh and Qalun (from Nafi'), with reciters of both
who check every rule and correct the data. A first test shows the v2 model already hears Warsh al-Fatiha cleanly,
with no false warnings. The plan is to fine-tune v2 with a few new sounds (imala/taqlil, the softened hamza of
tasheel) and a Warsh reference in the Madani numbering, credited to Tilawa under CC BY 4.0.

The `models-v2` release has the int8 ONNX files only. Would you be willing to share the **fp32 weights** (the
PyTorch checkpoint, e.g. `ckpt_avg3.pt` for `v2-full-r1`, or the fp32 ONNX the model card lists) so we can fine-tune
from them rather than from a dequantized int8 file? If the lite model's checkpoint is available too, even better.

Two small questions, if you have time:
1. Is `modal/v2_student_train.py` with `--init checkpoint` the recipe you'd recommend for a fine-tune like this?
2. Would you be interested in the result (a Warsh/Qalun model and reference) for Tilawa itself, once it works?

Jazakum Allahu khayran,
[name]
