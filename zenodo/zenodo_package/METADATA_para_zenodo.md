# Metadatos sugeridos para el formulario de Zenodo

Copia/pega esto (completando los corchetes) al crear el "New upload" en zenodo.org.

- **Upload type:** Dataset (si subes ambos archivos juntos como un solo depósito,
  Zenodo permite tipo "Dataset" aunque incluya código; alternativamente puedes
  hacer dos depósitos separados: uno "Dataset" para el CSV y otro "Software" para el .c)

- **Title:**
  Experimental biodegradation data and simulation code for PHBV/TPU blend films

- **Authors:** [Apellido, Nombre; Apellido2, Nombre2; ...] — añade ORCID si tienes

- **Description:**
  Experimental compostability data (ISO 20200, 58 °C, 41 days) and accompanying
  C simulation code (voxel-based erosion/co-degradation model) for PHBV/TPU blend
  films at compositions from 100:0 to 0:100. Supporting data for the manuscript
  submitted to Polymers (MDPI). See README.md for details.

- **Keywords:** PHBV; TPU; biodegradation; compostability; polymer blends;
  simulation model; ISO 20200

- **License:**
  - CC-BY 4.0 para los datos (recomendado)
  - Si el código va en el mismo depósito, Zenodo aplica una sola licencia al
    depósito completo — si quieres licencias distintas para datos y código,
    sepáralos en dos depósitos enlazados.

- **Related/alternate identifiers:** (rellenar cuando el paper tenga DOI)
  "Is supplement to" → DOI del artículo en Polymers

- **Funding:** [si aplica, número de proyecto/grant]

- **Version:** v1.0 (baseline model)

## Pasos en Zenodo

1. Entra a https://zenodo.org y haz login (o crea cuenta, es gratis).
2. "New upload" → arrastra `experimental_real.csv` y `modelo_v28_baseline.c`
   (y este `README.md`).
3. Rellena los campos de arriba.
4. Pulsa "Save" — esto genera un DOI en borrador que puedes citar en el paper
   ANTES de publicar formalmente (Zenodo permite reservar el DOI).
5. Cuando el paper esté aceptado/publicado, vuelve, añade el DOI final del
   artículo en "Related identifiers" y pulsa "Publish".
