# Project B

Technion Project B no. 11085 (HSDSL): an AI analyzer for Holter ECG signals, for a cardiologist at Rambam Hospital.

Our part is the **Long QT model**: it finds the Q, R, S and T points of each beat, measures QT and QTc, decides whether there is Long QT, and identifies the type (LQT1, LQT2, LQT3 or other). It will run inside one plugin for the hospital's Holter software, together with another team's Brugada model.

Start with `docs/planning/project_plans.md` (context and decisions) and `docs/planning/TODO.md` (tasks).
