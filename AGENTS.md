## Estimation EcoLogits par prompt

- Utilise l'API stable `POST https://api.ecologits.ai/v1/estimations/text` pour
  estimer les impacts d'une génération de texte.
- Envoie `provider`, `model_name`, `input_tokens` et `output_tokens`. Utilise
  l'identifiant réel du modèle pris en charge par EcoLogits;
- N'envoie jamais le texte du prompt, du code, ni aucune donnée confidentielle à
  EcoLogits : l'estimation requiert uniquement les identifiants du modèle et les
  nombres de tokens.
- Utilise les compteurs d'usage réels s'ils sont disponibles. Sinon, estime les
  tokens et indique clairement cette approximation dans `token_count_note`.
  `output_tokens` doit inclure les tokens de réponse et de raisonnement quand
  ils sont connus. Ne prétends pas connaître le nombre réel de tokens de
  raisonnement si la télémétrie ne l'expose pas.
- L'API valide `input_tokens`, mais sa documentation précise qu'ils n'affectent
  pas encore le calcul. Les résultats sont des intervalles `min`/`max`, pas une
  valeur exacte. Enregistre les impacts renvoyés au niveau supérieur :
  énergie (kWh), GWP (kgCO2eq), ADPe (kgSbeq), énergie primaire (MJ), et
  consommation d'eau (L), ainsi que les avertissements.
- Ajoute une ligne par prompt à `backend/emissions/conso_agent.csv`, en
  respectant son en-tête : timestamp UTC, prompt, modèle, compteurs de tokens,
  intervalles d'impacts, avertissements EcoLogits et note sur la précision des
  compteurs.
- Si l'API échoue ou ne reconnaît pas le modèle, n'invente pas de score : signale
  l'échec et n'ajoute pas une ligne d'estimation présentée comme valide.
- Pour compacter les rapports, arrête d'abord le backend puis lance
  `uv run --directory backend python -m emissions.compact_reports`. Le script
  conserve le résumé cumulé des anciennes lignes et la dernière ligne brute
  dans `emissions.csv` et `conso_agent.csv`.
