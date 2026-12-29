Jiri Kvita
December 2025


*** General description

 -- Core simulation routines: airsim.py
 -- Constants and steering (new physics, aka Z'): consts.py
 -- Running script: run_airsim.py # also steering what primary particle!
Usage:
./run_airsim.py -h
Usage: ./run_airsim.py [logE(eV)=13.5] [iteration=0] [batch=0] [draw=1]
E.g.
./run_airsim.py 12.9
or, in GeV:
./run_airsim.py 50000 # 50 TeV


*** Personal work flow:

./GetAll.sh


in cmpXmean in main(), need to choose whether to use plotSsigma or not;-)
similar in drawCmpGraphs.py (there it's governed by xtag)
in drawCmpGraphs, also select which set of graphs to compare (grsNames*)

default model: (adds automatically also one more directory, root_Inel_0.45_sigmaInel_0.2_C_10_Csigma_3_mnlEM1.125_mnlHad999.0)
./cmpXmean.py root_Inel_0.45_sigmaInel_0.2_C_10_Csigma_3_mnlEM1.125_mnlHad999.0_testNoNewPhysWithNewPhysArea

./runCmpAll.sh

./drawCmpGraphs.py

./quickPlotStdVsXmaxCmp.py

GUI launcher for the above workflow:
./masterGui.py
Test-shower GUI:
./gui.py

Extended technical documentation:
doc/documentation.tex
doc/documentation.pdf


*** Output directory tags (root_...)

The ROOT output directory is built in run_airsim.py as:
  root + world.Tunables.makeTag()
so you get names like:
  root_Inel_0.45_sigmaInel_0.2_C_10_Csigma_3_mnlEM1.125_mnlHad99.0
or (with new physics enabled):
  root_Inel_0.45_sigmaInel_0.2_C_10_Csigma_3_mnlEM1.125_mnlHad99.0_Zprime_100.0_Gamma_10.0_mode_ee_xsectFrac_1.00

Tag meaning (from consts.py tunables.makeTag()):
  Inel_<value>         = Inelasticity
  sigmaInel_<value>    = sigmaInelasticity
  C_<value>            = PionsConst (charged-pion multiplicity normalization)
  Csigma_<value>       = sigmaPionConst
  mnlEM<value>         = maxNlengthsEM (max EM interaction lengths)
  mnlHad<value>        = maxNlengthsHad (max hadronic interaction lengths)

Optional new-physics suffix appears only if doNewPhysics=True:
  Zprime_<value>       = MZprime [GeV]
  Gamma_<value>        = GammaZprime [GeV]
  mode_<pipi|mumu|ee>  = decay mode
  xsectFrac_<value>    = MZprimeHadXsectFraction

Note:
  mnlHad can appear as 99.0 or 999.0 depending on your settings/version.
  Local setup is intentionally mnlHad=99.0 to reduce risk that local test outputs overwrite production ROOT results.
  For production runs, manually switch maxNlengthsHad to 999.0 in consts.py (see comment: "PRODUCTION: 999!").



