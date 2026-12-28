# Notes: datasets we could add

## ECGRDVQ and ECGDMMLD (read, PhysioNet pages)
https://physionet.org/content/ecgrdvq/1.0.0/ (1.4 GB) | https://physionet.org/content/ecgdmmld/1.0.0/ (1.1 GB)
- Open access (ODC-BY). 22 healthy people each, 12 leads, 500 Hz, 10 s. 5,232 and 4,211 ECGs, before and after QT-prolonging drugs (dofetilide, quinidine and others).
- Median beats with marks: QRS onset/offset, T peak, SECOND T PEAK when present, T end. Tables with QT, T amplitude, asymmetry, flatness.
- Marks are semi-automatic, on one combined signal, not per lead.

## THEW Long QT Holters, E-HOL-03-0480-013 (snippet; the site did not respond)
http://thew-project.org/Database/E-HOL-03-0480-013.html | https://heart-thew.heart.rochester.edu/
- 480 Holters, 307 patients: LQT1 246, LQT2 145, LQT3 35 recordings. 2-3 leads, 200 Hz. Access terms not checked.

- Vicente et al. 2015 describes the ECGRDVQ study: https://cipaproject.org/wp-content/uploads/2016/12/Vicente-Comprehensive-T-wave-morphology-JAHA-2015.pdf . Notched T waves appeared in 14 of 22 people on dofetilide and 18 of 21 on quinidine. Readers did not know the treatment or time.
- The notch itself was found automatically, on the first combined (PCA) lead.
- THEW access: older pages say free for non-profit groups after signing a data agreement, but some pages list fees. Confirm with them.
