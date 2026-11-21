# صوت اللعبة

الصوت متولّد بمحرك Piper المفتوح المصدر وبدون إنترنت، بصوت `ar_JO-SA_miro_V2-high`
(نسخة sherpa-onnx: `vits-piper-ar_JO-SA_miro_V2-high`).

- `phrases-diacritized.txt`: كل عبارة مشكّلة باليد، بنفس ترتيب `window.__noorPhrases()` باللعبة.
  نص الصوت يختلف شوية عن النص المكتوب حتى يطلع اللفظ أوضح (مثلاً «قال» بدال «كال»).
- `gen.py`: يولّد ملف MP3 لكل عبارة (`python3 gen.py <model.onnx> <outdir> phrases-diacritized.txt`).

لكل عبارة انولدت 4 نسخ بسرعات مختلفة، وانختارت النسخة الأوضح عن طريق تفريغها بـ Whisper Turbo
ومقارنتها بالنص. متوسط نسبة الخطأ نزل من 27% إلى 11% (وبالجمل الطويلة أقل من 8%).
بعدها الصوت ينحط بمتغير `VOICE` داخل `RihlatAlNoor.html`.
