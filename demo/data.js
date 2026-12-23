const DATA = {
 "plan": {
  "Ayakta tedavi": {
   "limit": 30000,
   "wait": 0,
   "rin": 0.2,
   "rout": 0.4,
   "docs": [
    "Fatura",
    "Reçete veya istem"
   ]
  },
  "Yatarak tedavi": {
   "limit": 500000,
   "wait": 90,
   "rin": 0.0,
   "rout": 0.2,
   "docs": [
    "Fatura",
    "Epikriz"
   ]
  },
  "Görüntüleme": {
   "limit": 40000,
   "wait": 0,
   "rin": 0.2,
   "rout": 0.4,
   "docs": [
    "Fatura",
    "Reçete veya istem",
    "Tetkik sonucu"
   ]
  },
  "Fizik tedavi": {
   "limit": 25000,
   "wait": 180,
   "rin": 0.2,
   "rout": 0.4,
   "docs": [
    "Fatura",
    "Reçete veya istem",
    "Seans çizelgesi"
   ]
  },
  "Doğum": {
   "limit": 80000,
   "wait": 365,
   "rin": 0.2,
   "rout": 0.4,
   "docs": [
    "Fatura",
    "Epikriz"
   ]
  }
 },
 "model": {
  "procedure": {
   "Apandisit ameliyatı": 2.03685957,
   "Bel tedavisi, 10 seans": 0.14499531,
   "Diz artroskopisi": 2.28199968,
   "Diz tedavisi, 10 seans": 0.0766371,
   "Gözlem yatışı": 0.85077917,
   "Kan tahlili paketi": -1.90346328,
   "Kontrol muayenesi": -2.0856864,
   "Küçük müdahale": -0.9911504,
   "MR": -0.61804982,
   "Normal doğum": 1.59877277,
   "Safra kesesi ameliyatı": 2.1986204,
   "Sezaryen": 1.84931476,
   "Tomografi": -0.84424393,
   "Ultrason": -1.62461989,
   "Uzman muayenesi": -1.70767134
  },
  "city": {
   "Büyükşehir": 0.62452141,
   "Küçük il": 0.23966692,
   "Orta ölçekli il": 0.39890538
  },
  "hospital": {
   "A sınıfı": 0.69342781,
   "B sınıfı": 0.39807151,
   "C sınıfı": 0.1715944
  },
  "day": 0.2183485,
  "mean": 8.6143199,
  "threshold": 0.3320442
 },
 "amounts": {
  "train": 9000,
  "test": 3000,
  "inflated": 119,
  "flagged": 154,
  "caught": 108,
  "recall": 0.907563025210084,
  "precision": 0.7012987012987013,
  "median_abs_error": 0.10746156405052854
 },
 "test": {
  "claims": 10000,
  "outcomes": {
   "Onay önerisi": 5930,
   "Ret önerisi": 1879,
   "Belge bekleniyor": 1565,
   "Kısmi onay önerisi": 626
  },
  "denied": 3444,
  "multi_reason": 460,
  "single_advised": 2692,
  "single_denied_again": 249,
  "single_advised_multi": 253,
  "single_denied_again_multi": 249,
  "full_paths": {
   "doğrulandı": 2692,
   "yok": 752
  }
 }
};
