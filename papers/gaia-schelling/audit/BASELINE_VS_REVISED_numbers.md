# Manuscript numbers: baseline vs revised

124 changed, 0 removed, 195 added, 157 unchanged.

## Changed

| Macro | Baseline | Revised |
|---|---:|---:|
| `FrameEarthTol` | 46 | 46.2 |
| `FrameLsrTol` | 51 | 50.7 |
| `FrameGalTol` | 19 | 19.1 |
| `FrameCmbTol` | 167 | 167.5 |
| `FrameEarthTolSoft` | 61 | 61.0 |
| `FrameLsrTolSoft` | 66 | 65.5 |
| `FrameGalTolSoft` | 34 | 33.9 |
| `FrameCmbTolSoft` | 182 | 182.3 |
| `FrameMinTolAll` | 19 | 18.5 |
| `LORotLo` | 258 | 263.8 |
| `LORotHi` | 272 | 266.0 |
| `EJointOneBeam` | 0.0025 | 0.002 |
| `EJointOneBeamSoft` | 0.00075 | 0.00037 |
| `EJointOneBeamAltEv` | 0.0012 | 0.0015 |
| `EJointOneLoc` | 0.0013 | 0.001 |
| `EJointOneLocSoft` | 0.00032 | 9.3e-5 |
| `EJointOneLocAltEv` | 0.00036 | 0.00061 |
| `EJointTenBeam` | 0.025 | 0.022 |
| `EJointTenBeamSoft` | 0.0088 | 0.0046 |
| `EJointTenBeamAltEv` | 0.013 | 0.014 |
| `EJointTenLoc` | 0.013 | 0.011 |
| `EJointTenLocSoft` | 0.0041 | 0.0014 |
| `EJointTenLocAltEv` | 0.004 | 0.0056 |
| `EJointOrbitBeam` | 0.47 | 0.82 |
| `EJointOrbitBeamSoft` | 0.24 | 0.5 |
| `EJointOrbitBeamAltEv` | 0.37 | 0.68 |
| `EJointOrbitLoc` | 0.14 | 0.27 |
| `EJointOrbitLocSoft` | 0.12 | 0.21 |
| `EJointOrbitLocAltEv` | 0.07 | 0.22 |
| `EEllOneBeam` | 2.9 | 3.1 |
| `EEllOneBeamAltEv` | 2.9 | 3 |
| `EEllOneLoc` | 0.56 | 0.65 |
| `EEllOneLocAltEv` | 0.54 | 0.62 |
| `EEllTenBeam` | 30 | 32 |
| `EEllTenBeamAltEv` | 29 | 31 |
| `EEllTenLoc` | 5.6 | 6.4 |
| `EEllTenLocAltEv` | 5.4 | 6.1 |
| `MaxJointTenBeam` | 0.013 | 0.014 |
| `MaxJointTenBeamSoft` | 0.0053 | 0.0026 |
| `MaxJointTenBeamAltEv` | 0.0073 | 0.0063 |
| `MaxJointTenLoc` | 0.0099 | 0.01 |
| `MaxJointTenLocSoft` | 0.004 | 0.0012 |
| `MaxJointTenLocAltEv` | 0.0029 | 0.0047 |
| `NControls` | 1000 | 999 |
| `NControlsFailed` | 0 | 1 |
| `EJointOneBeamCtlMed` | 0.00072 | 0.00094 |
| `EJointOneBeamCtlNinetyFive` | 0.0075 | 0.0081 |
| `EJointOneBeamP` | 0.24 | 0.32 |
| `EJointOneBeamSoftCtlMed` | 0.00011 | 0.00015 |
| `EJointOneBeamSoftCtlNinetyFive` | 0.0033 | 0.0029 |
| `EJointOneBeamSoftP` | 0.22 | 0.34 |
| `EJointOneLocCtlMed` | 8.7e-6 | 1.1e-5 |
| `EJointOneLocCtlNinetyFive` | 0.0015 | 0.0019 |
| `EJointOneLocP` | 0.06 | 0.10 |
| `EJointOneLocSoftCtlMed` | 1.5e-7 | 2.8e-7 |
| `EJointOneLocSoftCtlNinetyFive` | 0.00054 | 0.00056 |
| `EJointOneLocSoftP` | 0.08 | 0.14 |
| `EJointTenBeamCtlMed` | 0.0074 | 0.0097 |
| `EJointTenBeamCtlNinetyFive` | 0.076 | 0.078 |
| `EJointTenBeamP` | 0.23 | 0.29 |
| `EJointTenBeamSoftCtlMed` | 0.0012 | 0.0014 |
| `EJointTenBeamSoftCtlNinetyFive` | 0.032 | 0.03 |
| `EJointTenBeamSoftP` | 0.21 | 0.30 |
| `EJointTenLocCtlMed` | 8.3e-5 | 0.00011 |
| `EJointTenLocCtlNinetyFive` | 0.014 | 0.019 |
| `EJointTenLocP` | 0.06 | 0.09 |
| `EJointTenLocSoftCtlMed` | 1.7e-6 | 3.1e-6 |
| `EJointTenLocSoftCtlNinetyFive` | 0.0056 | 0.006 |
| `EJointTenLocSoftP` | 0.06 | 0.11 |
| `EJointOrbitBeamCtlMed` | 0.43 | 0.47 |
| `EJointOrbitBeamCtlNinetyFive` | 1.1 | 1.2 |
| `EJointOrbitBeamP` | 0.46 | 0.21 |
| `EJointOrbitBeamSoftCtlMed` | 0.13 | 0.14 |
| `EJointOrbitBeamSoftCtlNinetyFive` | 0.59 | 0.66 |
| `EJointOrbitBeamSoftP` | 0.31 | 0.11 |
| `EJointOrbitLocCtlMed` | 0.033 | 0.041 |
| `EJointOrbitLocCtlNinetyFive` | 0.36 | 0.37 |
| `EJointOrbitLocP` | 0.22 | 0.11 |
| `EJointOrbitLocSoftCtlMed` | 0.0027 | 0.0033 |
| `EJointOrbitLocSoftCtlNinetyFive` | 0.2 | 0.19 |
| `EJointOrbitLocSoftP` | 0.10 | 0.04 |
| `EEllOneBeamCtlMed` | 2.2 | 2.4 |
| `EEllOneBeamCtlNinetyFive` | 4.6 | 5 |
| `EEllOneBeamP` | 0.30 | 0.29 |
| `EEllOneLocCtlMed` | 0.37 | 0.4 |
| `EEllOneLocCtlNinetyFive` | 0.86 | 0.95 |
| `EEllOneLocP` | 0.24 | 0.18 |
| `EEllTenBeamCtlMed` | 22 | 24 |
| `EEllTenBeamCtlNinetyFive` | 46 | 50 |
| `EEllTenBeamP` | 0.26 | 0.27 |
| `EEllTenLocCtlMed` | 3.8 | 4 |
| `EEllTenLocCtlNinetyFive` | 8.6 | 9.4 |
| `EEllTenLocP` | 0.23 | 0.18 |
| `MaxJointTenBeamCtlMed` | 0.0043 | 0.0055 |
| `MaxJointTenBeamCtlNinetyFive` | 0.053 | 0.051 |
| `MaxJointTenBeamP` | 0.27 | 0.28 |
| `MaxJointTenBeamSoftCtlMed` | 0.00079 | 0.00092 |
| `MaxJointTenBeamSoftCtlNinetyFive` | 0.028 | 0.024 |
| `MaxJointTenBeamSoftP` | 0.23 | 0.32 |
| `MaxJointTenLocCtlMed` | 7.5e-5 | 9.9e-5 |
| `MaxJointTenLocCtlNinetyFive` | 0.014 | 0.017 |
| `MaxJointTenLocP` | 0.07 | 0.09 |
| `MaxJointTenLocSoftCtlMed` | 1.5e-6 | 2.5e-6 |
| `MaxJointTenLocSoftCtlNinetyFive` | 0.0052 | 0.0053 |
| `MaxJointTenLocSoftP` | 0.06 | 0.11 |
| `NMetricsCompared` | 48 | 156 |
| `PMinAll` | 0.06 | 0.01 |
| `AnNssOrbitLocCtlMed` | 6.11 | 6.12 |
| `AnRuweBeamCtlMed` | 145 | 144 |
| `AnHephBeamCtlMed` | 0.301 | 0.302 |
| `AnHephLocCtlMed` | 3.47e-18 | 3.95e-18 |
| `EirpBeamMedian` | 4.3e21 | 4.2e21 |
| `InjTplDex` | 0.15 | 0.14 |
| `InjThrOneFive` | 0.0054 | 0.0053 |
| `InjEffCompOneFive` | 30 | 31 |
| `InjThrOneOne` | 0.014 | 0.011 |
| `InjEffOneOne` | 46 | 50 |
| `InjEffCompOneOne` | 24 | 26 |
| `InjPrvMedOne` | 0.29 | 0.28 |
| `InjThrTenFive` | 0.053 | 0.051 |
| `InjEffCompTenFive` | 27 | 26 |
| `InjThrTenOne` | 0.16 | 0.14 |
| `InjEffTenOne` | 36 | 38 |
| `InjEffCompTenOne` | 18 | 19 |

## Removed

none

## Added

| Macro | Value |
|---|---:|
| `BeamDec` | 40 |
| `LOExcludedValue` | 120.162 |
| `LOExcludedPrev` | 120.167 |
| `LOExcludedNext` | 120.168 |
| `LOExcludedUTC` | 03:06:49 |
| `LOAllGsrRms` | 0.81 |
| `LOAllBaryRms` | 6.67 |
| `LOAllLsrRms` | 7.24 |
| `LORobustGsrMad` | 0.38 |
| `LORobustBaryMad` | 5.71 |
| `LOGsrSixtyFourChi` | 3.0 |
| `LOGsrSixtyFourResidSlope` | 5.1 |
| `LORotChi` | 1.11 |
| `LORotLoNinetyFive` | 262.8 |
| `LORotHiNinetyFive` | 267.2 |
| `LORotNoSsm` | 246 |
| `LORotNoSsmChi` | 1.08 |
| `LORotEquinox` | 263 |
| `LORotApexFifty` | 265 |
| `LORotAllRows` | 268 |
| `LORotNoDiurnal` | 342 |
| `ZpMendez` | 120.1 |
| `OrderMendez` | inverted |
| `FreqPubMendez` | 1420.726 |
| `ZpSoft` | 120.0 |
| `OrderSoft` | inverted |
| `ZpEhman` | 119.9 |
| `OrderEhman` | original |
| `FreqPubEhman` | 1420.4556 |
| `ZpKraus` | 120.0 |
| `OrderKraus` | original |
| `FreqPubKraus` | 1420.3556 |
| `VelSkyEhman` | 1420.4556 |
| `VelTopoEhman` | -10.6 |
| `VelHelioEhman` | -27.4 |
| `VelSkyKraus` | 1420.3556 |
| `VelTopoKraus` | 10.6 |
| `VelHelioKraus` | -6.3 |
| `FrameEarthTolEhman` | 7.3 |
| `FrameLsrTolEhman` | 11.8 |
| `FrameGalTolEhman` | 19.8 |
| `FrameCmbTolEhman` | 128.6 |
| `FrameEarthTolKraus` | 7.3 |
| `FrameLsrTolKraus` | 2.7 |
| `FrameGalTolKraus` | 34.4 |
| `FrameCmbTolKraus` | 114.0 |
| `FrameMinTolMendez` | 18.5 |
| `FrameClosestMendez` | Galactic rest |
| `FrameMinTolSoft` | 33.3 |
| `FrameClosestSoft` | Galactic rest |
| `FrameMinTolEhman` | 7.3 |
| `FrameClosestEhman` | Earth-targeted |
| `FrameMinTolKraus` | 2.7 |
| `FrameClosestKraus` | local standard of rest |
| `ERvBeamEhman` | 12 |
| `ERvBeamEhmanCtlMed` | 12 |
| `ERvBeamEhmanP` | 0.54 |
| `EJointOneBeamEhman` | 0.014 |
| `EJointOneBeamEhmanCtlMed` | 0.011 |
| `EJointOneBeamEhmanP` | 0.36 |
| `EJointTenBeamEhman` | 0.14 |
| `EJointTenBeamEhmanCtlMed` | 0.11 |
| `EJointTenBeamEhmanP` | 0.39 |
| `MaxJointTenBeamEhman` | 0.028 |
| `MaxJointTenBeamEhmanCtlMed` | 0.034 |
| `MaxJointTenBeamEhmanP` | 0.60 |
| `ERvBeamKraus` | 13 |
| `ERvBeamKrausCtlMed` | 14 |
| `ERvBeamKrausP` | 0.64 |
| `EJointOneBeamKraus` | 0.014 |
| `EJointOneBeamKrausCtlMed` | 0.013 |
| `EJointOneBeamKrausP` | 0.47 |
| `EJointTenBeamKraus` | 0.15 |
| `EJointTenBeamKrausCtlMed` | 0.13 |
| `EJointTenBeamKrausP` | 0.43 |
| `MaxJointTenBeamKraus` | 0.059 |
| `MaxJointTenBeamKrausCtlMed` | 0.041 |
| `MaxJointTenBeamKrausP` | 0.34 |
| `CasStarRv` | -8.1 |
| `CasStarRvErr` | 0.3 |
| `CasStarPell` | 1.00 |
| `CasStarW` | 0.08 |
| `CasStarPrvMendez` | <10^{-6} |
| `CasStarJointMendez` | <10^{-6} |
| `CasStarPrvSoft` | <10^{-6} |
| `CasStarJointSoft` | <10^{-6} |
| `CasStarPrvEhman` | <10^{-6} |
| `CasStarJointEhman` | <10^{-6} |
| `CasStarPrvKraus` | 0.28 |
| `CasStarJointKraus` | 0.023 |
| `EJointOneBeamIndep` | 0.002 |
| `EEllOneBeamIndep` | 3.1 |
| `MaxJointOneBeamIndep` | 0.0013 |
| `EJointOneBeamPlxNone` | 0.0025 |
| `EEllOneBeamPlxNone` | 2.9 |
| `MaxJointOneBeamPlxNone` | 0.0014 |
| `EJointOneBeamPlxSyst` | 0.0019 |
| `EEllOneBeamPlxSyst` | 3.1 |
| `MaxJointOneBeamPlxSyst` | 0.001 |
| `EJointOneBeamRvClean` | 0.002 |
| `EJointOneBeamRvCleanP` | 0.32 |
| `EJointOneGdec` | 0.0017 |
| `EJointOneGdecP` | 0.33 |
| `EJointTenBeamIndep` | 0.022 |
| `EEllTenBeamIndep` | 32 |
| `MaxJointTenBeamIndep` | 0.014 |
| `EJointTenBeamPlxNone` | 0.025 |
| `EEllTenBeamPlxNone` | 30 |
| `MaxJointTenBeamPlxNone` | 0.013 |
| `EJointTenBeamPlxSyst` | 0.02 |
| `EEllTenBeamPlxSyst` | 31 |
| `MaxJointTenBeamPlxSyst` | 0.011 |
| `EJointTenBeamRvClean` | 0.022 |
| `EJointTenBeamRvCleanP` | 0.29 |
| `EJointTenGdec` | 0.018 |
| `EJointTenGdecP` | 0.31 |
| `NEffGdec` | 10,647 |
| `NRvSingle` | 521 |
| `NRvSystemic` | 4.5 |
| `NRvVariable` | 6.5 |
| `RvFracBeam` | 4.3 |
| `CtlNLocal` | 173 |
| `CtlNPos` | 653 |
| `WowLField` | 11.7 |
| `EJointOneBeamPLocal` | 0.51 |
| `EJointOneBeamPPos` | 0.27 |
| `EJointTenBeamPLocal` | 0.49 |
| `EJointTenBeamPPos` | 0.26 |
| `EEllTenBeamPLocal` | 0.53 |
| `EEllTenBeamPPos` | 0.19 |
| `ERvBeamPLocal` | 0.75 |
| `ERvBeamPPos` | 0.40 |
| `MaxJointTenBeamPLocal` | 0.42 |
| `MaxJointTenBeamPPos` | 0.25 |
| `EJointOneLocPLocal` | 0.20 |
| `EJointOneLocPPos` | 0.11 |
| `EJointOneLocZeroFrac` | 17 |
| `PPrimary` | 0.32 |
| `FwPAll` | 0.34 |
| `FwMinPAll` | 0.014 |
| `FwNAll` | 141 |
| `FwPStrict` | 0.69 |
| `FwMinPStrict` | 0.086 |
| `FwNStrict` | 81 |
| `FwPPrimary` | 0.31 |
| `FwMinPPrimary` | 0.087 |
| `FwNPrimary` | 21 |
| `MaxJointOrbitBeamMendez` | 0.33 |
| `MaxJointOrbitBeamMendezP` | 0.13 |
| `MaxJointOrbitBeamSoft` | 0.33 |
| `MaxJointOrbitBeamSoftP` | 0.06 |
| `MaxJointOrbitBeamEhman` | 0.72 |
| `MaxJointOrbitBeamEhmanP` | 0.04 |
| `MaxJointOrbitBeamKraus` | 0.83 |
| `MaxJointOrbitBeamKrausP` | 0.03 |
| `TychoStarD` | 93 |
| `TychoStarRv` | 0.2 |
| `TychoStarRvErr` | 2.0 |
| `TychoStarW` | 0.90 |
| `TychoStarPell` | 0.93 |
| `TychoStarG` | 13.8 |
| `FarStarD` | 870 |
| `FarStarRv` | -78.7 |
| `FarStarRvErr` | 1.2 |
| `FarStarW` | 0.96 |
| `FarStarPell` | 0.34 |
| `FarStarG` | 12.9 |
| `InjFarSplitOneFive` | 5.1 |
| `InjEffLoOneFive` | 59 |
| `InjEffHiOneFive` | 64 |
| `InjFarSplitOneOne` | 1.1 |
| `InjEffLoOneOne` | 45 |
| `InjEffHiOneOne` | 53 |
| `InjSnrLowOne` | 21 |
| `InjSnrHighOne` | 95 |
| `InjErvLowOne` | 91 |
| `InjErvHighOne` | 27 |
| `InjFarSplitTenFive` | 5.3 |
| `InjEffLoTenFive` | 55 |
| `InjEffHiTenFive` | 61 |
| `InjFarSplitTenOne` | 1.1 |
| `InjEffLoTenOne` | 36 |
| `InjEffHiTenOne` | 45 |
| `InjSnrLowTen` | 20 |
| `InjSnrHighTen` | 90 |
| `InjErvLowTen` | 88 |
| `InjErvHighTen` | 21 |
| `GeoMaxDtau` | 2.1 |
| `GeoMaxRatio` | 0.35 |
| `GeoPerArcmin` | 0.91 |
| `GeoNStars` | 41 |
| `DopplerDiff` | 0.012 |
| `GeoMaxDp` | 0.0013 |
| `GeoJointBefore` | 0.00195 |
| `GeoJointAfter` | 0.00196 |
