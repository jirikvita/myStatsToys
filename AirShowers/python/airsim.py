#!/usr/bin/python

# was: #!/usr/bin/python3
# Po 19. srpna 2024, 17:50:37 CEST
# 5.9.2024

# TODO
# enable possibility of separate particle histograms
# ...and no to keep particles in memory!
# finish Xmax unc. in plotting

import ROOT

from math import sqrt, pow, log, exp, log10
import os, sys, getopt
import random
from dataclasses import dataclass
from typing import Optional
from math import pow, log, exp, sqrt
from numpy.random import exponential as exponential
from numpy.random import poisson as Poisson

from utils import *
from consts import *

cans = []
stuff = []


##########################################
class cworld():
    def __init__(self, debug = 0):
        self.can = None
        self.x0 = 0.0
        self.y0 = 0.
        #self.xscale = 0.00015
        #self.yscale = 0.0035

        self.SFy = 0.3    # for separating particles in y for drawing; using rad./int. lengths
        self.gammaySF = 8.
        self.elySF = 0.3
        self.piySF = 0.08
        self.deltaY = 0.7 # particles fork visual factor

        self.x1, self.x2 = 0., 4000. # 4000!!! #/ 5 # HACK FOR FE #g/cm2  #self.xscale*50
        DY = 1. ## alt. 0.18 DEF: 1. #/ 2. # HACK for Fe!
        self.y1, self.y2 = -DY, DY
                
        self.maxgen = 0
        self.steps = 0

        self.debug = debug

        self.Tunables = tunables()
        return
    
    def updateTunables(self, argv):
        if len(argv) < 1:
            return
        if len(argv) > 0:
            try:
                self.Tunables.Inelasticity = float(argv[0])
                print(f'Updated inelasticity based on command line argument to {argv[0]}')
            except:
                print(f'Failed to update inelasticity based on command line argument {argv[0]} !')
        if len(argv) > 1:
            try:
                self.Tunables.sigmaInelasticity = float(argv[1])
                print(f'Updated sigmaInel based on command line argument to {argv[1]}')
            except:
                print(f'Failed to update sigmaInel based on command line argument {argv[1]} !')
        if len(argv) > 2:
            try:
                self.Tunables.PionsConst = float(argv[2])
                print(f'Updated Nch based on command line argument to {argv[2]}')
            except:
                print(f'Failed to update Nch based on command line argument {argv[2]} !')
        if len(argv) > 3:
            try:
                self.Tunables.sigmaPionConst = float(argv[3])
                print(f'Updated Nch sigma  based on command line argument to {argv[3]}')
            except:
                print(f'Failed to update Nch sigma  based on command line argument {argv[3]} !')
        if len(argv) > 4:
            try:
                self.Tunables.maxNlengthsEM = float(argv[4])
                print(f'Updated maxNlengthsEM based on command line argument to {argv[4]}')
            except:
                print(f'Failed to update maxNlengthsEM based on command line argument {argv[4]} !')
        if len(argv) > 5:
            try:
                self.Tunables.maxNlengthsHad = float(argv[5])
                print(f'Updated maxNlengthsHad based on command line argument to {argv[5]}')
            except:
                print(f'Failed to update maxNlengthsHad based on command line argument {argv[5]} !')
        print('Done updating tunables based on command line arguments!')
            
        

    def PrintPars(self):
        self.Tunables.Print()
   
    #def UpdateMaxGen(self):
    #    self.maxgen = self.maxgen + 1
    
    def Draw(self):
        print('Drawing the world...')
        canname = 'ShowerVis'
        cw, ch = 1200, 600
        #cw, ch = 1600, 1400
        self.can = ROOT.TCanvas(canname, canname, 0, 0, cw, ch)
        self.can.Draw()
        self.can.cd()
        
        ny = 5
        nb = 1000
        self.h2 = ROOT.TH2D("worldhisto", ";x[g/cm^{2}];y[arb.];", nb, self.x1, self.x2, nb, self.y1, self.y2)
        self.h2.SetStats(0)
        if self.useDarkStyle:
            self.h2.GetYaxis().SetAxisColor(ROOT.kWhite)
            self.h2.GetYaxis().SetLabelColor(ROOT.kWhite)
            self.h2.GetYaxis().SetTitleColor(ROOT.kWhite)

        self.h2.Draw()
        return self.can, self.h2

    ##########################################
    def makeOutHistos(self, iteration, rtag, ropt, rootdir = 'simulated/root/'):
        hname = f'h1Nx_{iteration}'
        htitle = ';x[g/cm^{2}];N'
        # THIS COULD BE INCREASED FOR BETTER XMAX GRANULARITY...
        # OR A GAUSSIAN FIT AT MAXIMUM COULD BE DONE LATER IN PROCESSING;)
        nb = 200
        x1 = 0
        x2 = 4000 ### 4000. #/ 5 # HACK FOR Fe # g/cm^2 #last.x*1.25
        os.system(f'mkdir -p {rootdir}')
        self.outfile = ROOT.TFile(rootdir + 'histos' + rtag + '_tmp.root', ropt)   
        self.h1Nx = ROOT.TH1D(hname, htitle, nb, x1, x2)

        self.h1s = {}
        self.h2s = {}

        if iteration == 0:
            ROOT.gDirectory.mkdir('Nhists')
        ROOT.gDirectory.cd('Nhists')
        
        E1, E2 = 0.*gGeV, 1e3*gGeV
        n1, n2 = -0.5, 999.5
        nb = 1000
        hname, htitle = f'Nhad0vsE_{iteration}', ';E[GeV];N_{had}'
        self.h2s["NhadE"] = ROOT.TH2D(hname, htitle, nb, E1, E2, nb, n1, n2)

        hname, htitle = f'Nch0vsE_{iteration}', ';E[GeV];N_{ch}'
        self.h2s["NchE"] = ROOT.TH2D(hname, htitle, nb, E1, E2, nb, n1, n2)
        hname, htitle = f'Npi0vsE_{iteration}', ';E[GeV];N_{#pi0}'
        self.h2s["Npi0E"] = ROOT.TH2D(hname, htitle, nb, E1, E2, nb, n1, n2)
        hname, htitle = f'NpvsE_{iteration}', ';E[GeV];N_{p}'
        self.h2s["NpE"] = ROOT.TH2D(hname, htitle, nb, E1, E2, nb, n1, n2)

        nb = 400
        hname, htitle = f'Nhad_{iteration}', ';N_{had}'
        self.h1s["Nhad"] = ROOT.TH1D(hname, htitle, nb, n1, n2)
        hname, htitle = f'Nch_{iteration}', ';N_{ch}'
        self.h1s["Nch"] = ROOT.TH1D(hname, htitle, nb, n1, n2)
        hname, htitle = f'Npi0_{iteration}', ';N_{#pi0}'
        self.h1s["Npi0"] = ROOT.TH1D(hname, htitle, nb, n1, n2)
        hname, htitle = f'Np_{iteration}', ';N_{p}'
        self.h1s["Np"] = ROOT.TH1D(hname, htitle, int(nb/10), n1, int(n2/10))

        hname, htitle = f'doNewPhys_{iteration}', ';do new physics'
        self.h1s["doNewPhys"] = ROOT.TH1D(hname, htitle, 2, -0.5, 1.5)
        hname, htitle = f'logEforNewPhys_{iteration}', ';logE for new physics'
        self.h1s["logEforNewPhys"] = ROOT.TH1D(hname, htitle, 1600, 0, 20)
        hname, htitle = f'partonFractions_{iteration}', ';x_{1,2};N'
        self.h1s["partonFractions"] = ROOT.TH1D(hname, htitle, 200, 0., 1.)
        hname, htitle = f'partonsFracProd_{iteration}', ';#sqrt{x_{1}x_{2}};N'
        self.h1s["partonsFracProd"] = ROOT.TH1D(hname, htitle, 200, 0., 1.)

        ROOT.gDirectory.cd('../')

        for hn,h1 in self.h1s.items():
            makeDarkAxes(h1)
        for hn,h2 in self.h2s.items():
            makeDarkAxes(h2)
        
##########################################
@dataclass(slots=True)
class cpart:
    # slots=True keeps per-particle memory overhead low for large showers.
    E: float
    pid: str
    x: float
    y: float
    yend: float
    xend: Optional[float] = None
        
##########################################
def checkResonantEnergy(E, world, useSqrtS=False):
    if useSqrtS:
        E0 = world.Tunables.MZprime - world.Tunables.GammaZprime
        E1 = world.Tunables.MZprime + world.Tunables.GammaZprime
    else:
        E0 = pow(world.Tunables.MZprime - world.Tunables.GammaZprime, 2) / (2.*gmass['p'])
        E1 = pow(world.Tunables.MZprime + world.Tunables.GammaZprime, 2) / (2.*gmass['p'])
    return E > E0 and E < E1

##########################################                    
def sampleGluonPartonFraction():
    # Typical low-x-enhanced gluon-like shape in [0,1].
    return random.betavariate(0.35, 5.0)

##########################################
def getZprimeDecayProducts(tunables):
    if tunables.decayMode == decayModes.kPiPi:
        return 'Pi', 'Pi'
    if tunables.decayMode == decayModes.kMuMu:
        return 'mu', 'mu'
    return 'e', 'e'

##########################################
def sampleHadronicInteractionX(part, length, world, halfSteps, tunables):
    if halfSteps:
        return part.x + length*log(2)
    max_had_dx = tunables.maxNlengthsHad*length
    dx = 10*max_had_dx
    while dx > max_had_dx:
        dx = exponential(length)
    x = part.x + dx
    if x > world.x2:
        x = world.x2
    return x

##########################################

def DrawParticle(part, world, halfSteps, verbose = 0):
    if verbose:
        print(f'Drawing particle {part.pid}...')
    x0, y0, SFy = world.x0, world.y0, world.SFy
    x1 = part.xend
    y1 = part.yend
    if x1 == None:
        # unterminated particle, possible end of shower
        if halfSteps:
            x1 = min(part.x + gLength[part.pid], world.x2)
        else:
            # random choice from falling exponential distribution, see
            # https://numpy.org/doc/2.1/reference/random/generated/numpy.random.exponential.html
            x1 = min(part.x + exponential(gLength[part.pid]), world.x2)

    #X1, Y1, X2, Y2 = x0 + xscale*part.x, y0 + yscale*part.y, x0 + xscale*x1, y0 + yscale*y1
    X1, Y1, X2, Y2 = x0 + part.x, y0 + part.y, x0 + x1, y0 + y1
    if verbose:
        print(f'   ...coors: {X1:1.3f}, {Y1:1.3f}, {X2:1.3f}, {Y2:1.3f}')
    line = ROOT.TLine(X1, Y1, X2, Y2)
    #line.SetNDC()
    alpha =  0.2 # * (world.maxgen - part.gen ) / world.maxgen + 0.1
    line.SetLineColorAlpha(gcol[part.pid], alpha)
    line.SetLineStyle(glst[part.pid])
    line.SetLineWidth(glwd[part.pid])
    #if verbose:
    #    print('...drawing...')
    line.Draw()
    return line


##########################################
#def ChooseNextInteractionPoint(part):
#    return x + gX0[part.pid]

##########################################

def genHadrons(pid, E, gamma, length, x, y, world, nMaxIters = 100):
    SFy, gammaySF, piySF = world.SFy, world.gammaySF, world.piySF
    # gen pions and actually also gammas from pi0 decay;)
    # and some additional protons, too;)
    hadrons_and_photons = []
    append_part = hadrons_and_photons.append
    rand = random.random
    debug = world.debug
    tunables = world.Tunables

    # exp. not good, rather indicative of total number of pions produced;)
    #nCharged = int( Poisson(world.Tunables.PionsConst)*pow(E/gGeV, world.Tunables.PionsExp))
    # DEFAULT LOG!
    # nCharged = int( Poisson(world.Tunables.PionsConst)*log(E/gGeV)) #*world.Tunables.PionsExp))
    nCharged = -1
    while  nCharged < 0: 
        # DEFAULT!!!
        nCharged = int( random.gauss(tunables.PionsConst, tunables.sigmaPionConst)*log(E/gGeV)) #*world.Tunables.PionsExp))
        # HACK!!!
        #nCharged = 10
        if nCharged <= 1:
            nCharged = 2
    
    PiZeroFrac = random.uniform(1/4., 1/3.)
    nNeutral = int( PiZeroFrac*nCharged / (1. - PiZeroFrac)  ) 
    ECh = E*(1. - PiZeroFrac)
    ENeutral = E*PiZeroFrac

    Ntot = nCharged + nNeutral

    #print('PiZeroFrac , nCharged, nNeutral: ',  PiZeroFrac , nCharged, nNeutral)

    if debug:
        print(f'E={E:0.1f}, pi0 frac. {PiZeroFrac:1.3f}, Asking for: nCharged={nCharged}, nNeutral={nNeutral}, Ntot={nCharged+nNeutral}')
    
    # make some additinal protons, addition to the leading one already done before in place where calling genHadrons!
    protonsToMake = 0
    # hmmm, seems like we're doing this only for protons, but we should
    # produce fast hadrons also in pion collisions! TODO! and COMPARE!
    # so try commenting this line:
    #if pid != 'pi':
    # produce more protons than 1, some random Poisson distr with mu of 1?
    protonsToMake = Poisson(lam=1) 
    # heuristics:
    # make sure at least one additional proton produced for impinging proton
    if pid == 'p' and protonsToMake == 0:
        protonsToMake = 1
    Esum = 0.
    protonsToProduce = 0 + protonsToMake
    x0_ch = 1.0*ECh
    lmb_ch = ECh / nCharged
    if nCharged > 2:
        lmb_ch = E *(nCharged-1) / (nCharged-2) / nCharged
    ymax_ch = ymax_pdf(x0_ch, lmb_ch)
    for ipi in range(0, nCharged):
        newpid = 'pi'
        if protonsToMake > 0:
            newpid = 'p'
            protonsToMake = protonsToMake - 1
        Epi = 999*ECh
        iter = 0
        while Esum + Epi > ECh:
            Epi = sample_from_custom_pdf(x0_ch, lmb_ch, ymax_ch)
            if debug > 2:
                print(f'    ...ipi: {ipi}/{nCharged}, iter {iter}: E={E:0.1f} Esum={Esum:0.1f} Epi={Epi:0.1f}')
            iter += 1
            if iter > nMaxIters:
                break
        # make the last particle, assure E conservation:
        if iter > nMaxIters:
            Epi = ECh - Esum
        Esum += Epi
        if debug > 2 and Epi > 20*gGeV:
            print(f'   ....Epi={Epi} part={newpid}')
        yrnd = getRndSign()*rand() / gamma
        append_part(cpart(Epi, newpid, x, y, y + yrnd*SFy*length*piySF))
        if iter > nMaxIters:
            nCharged = 1*ipi
            break

    #if ipi < nCharged:
    #    nCharged = 1*ipi
        
    world.h2s["NpE"].Fill(E, protonsToProduce + 1)
    world.h1s["Np"].Fill(protonsToProduce + 1)

    # and now pi0 --> gamma gamma:
    Esum = 0.
    x0_neutral = 0.0
    lmb_neutral = 0.0
    ymax_neutral = 0.0
    if nNeutral > 0:
        x0_neutral = 1.0*ENeutral
        lmb_neutral = ENeutral / nNeutral
        if nNeutral > 2:
            lmb_neutral = E *(nNeutral-1) / (nNeutral-2) / nNeutral
        ymax_neutral = ymax_pdf(x0_neutral, lmb_neutral)
    for ipi in range(0, nNeutral ):
        Epi = 999*ENeutral
        iter = 0
        while Esum + Epi >  ENeutral:
            Epi = sample_from_custom_pdf(x0_neutral, lmb_neutral, ymax_neutral)
            if debug > 2:
                print(f'    ...ipi: {ipi}/{nNeutral}, iter {iter}: E={E:0.1f} Esum={Esum:0.1f} Epi={Epi:0.1f}')
            iter += 1
            if iter > nMaxIters:
                break
        # make the last particle, assure E conservation:
        if iter > nMaxIters:
            Epi = ENeutral - Esum
        Esum += Epi
        
        #print('Epi neutr.', Epi)
        yrnd = getRndSign()*rand() / gamma
        zeta = rand()
        # uniform distribution within doppler boundaries
        # is actually well approximated for large gamma and beta of 1 by U(0, Epi0)
        append_part(cpart(    zeta*Epi, 'gamma', x, y, y + yrnd*SFy*length / gammaySF))
        append_part(cpart((1-zeta)*Epi, 'gamma', x, y, y - yrnd*SFy*length / gammaySF))
        if iter > nMaxIters:
            nNeutral = 1*ipi
            break

    #if ipi < nNeutral:
    #    nNeutral = 1*ipi
        
    if debug:
        print(f'                          Generated: nCharged={nCharged}, nNeutral={nNeutral}, Ntot={nCharged+nNeutral}')

    # to recompute!
    # bugfixed 20th Oct 2025!
    Ntot = nCharged + nNeutral
    # fill number of generated particle at this energy of the incident particle during the shower evolution
    world.h2s["NhadE"].Fill(E, Ntot)
    world.h2s["NchE"].Fill(E, nCharged)
    world.h2s["Npi0E"].Fill(E, nNeutral)

    world.h1s["Nhad"].Fill(Ntot)
    world.h1s["Nch"].Fill(nCharged)
    world.h1s["Npi0"].Fill(nNeutral)
    

    return hadrons_and_photons

##########################################
def twoParticleDecay(part, gamma, world, dy1, rnd1, dy2, rnd2, addSFy, pid0 = '', pid1 = '', decayRighAwayUniformly = False, verbose = 0):
    SFy = world.SFy * addSFy
    # decay the pion to a muon
    # less transverse separation
    xi = 0.5
    dx = 0
    length = 0.
    x = part.x
    y = part.y
    if not decayRighAwayUniformly:
        rnd1 = getRndSign()*random.random() / gamma
        rnd2 = -rnd1

        # take into account the Lorentz gamma factor
        length = gamma*gctau[part.pid]
        # random choice from falling exponential distribution, see
        # https://numpy.org/doc/2.1/reference/random/generated/numpy.random.exponential.html
        dx = exponential(length)
        x = min(part.x + dx, world.x2)
        xi = exp(-dx / length)
    else:
        xi = random.random()
        
    if verbose:
        print(f'              ...splitting primary {part.pid} using length={length}, xi={xi}')
    E1 = xi*part.E
    E2 = (1-xi)*part.E
    if verbose:
        print(f'              ...parent particle E={part.E}, split particle new energies: {E1}, {E2}')
    #SFpid = 1.
    if part.pid == 'mu':
        # hack the y of muons to be smaller, like pions
        length = gLength['pi']
    if pid0 == '': pid0 = gdaughters[part.pid][0]
    if pid1 == '': pid1 = gdaughters[part.pid][1]
    p1 = cpart(E1, pid0, x, y, y + (dy1 + rnd1)*SFy*length)
    p2 = cpart(E2, pid1, x, y, y + (dy2 + rnd2)*SFy*length)
    
    return [p1, p2], x

##########################################
def splitParticle(world, part, randomizeY, halfSteps, verbose = 0):
    if (not world.decayMuons and part.pid == 'mu') or part.pid == 'nu':
        return []
    if part.x >= world.x2*(1 - gEpsilon):
        return []
    y = part.yend
    pid = part.pid
    
    gammaySF = world.gammaySF
    elySF = world.elySF

    length = -1.
    gamma = 1

    if part.pid[0] != 'A':
        length = gLength[part.pid]
    
        if gmass[pid] > gEpsilon:
            gamma = part.E / gmass[pid]
        else:
            gamma = part.E / gmass['e'] * gammaySF
    
    SFy = world.SFy
    rnd1 = 0.
    rnd2 = 0.
    addSFy = 0.1

    deltaY = world.deltaY
    dy1, dy2, dy3, dy4 = deltaY, -deltaY, (1. - deltaY), -deltaY
    if randomizeY:
        dy1, dy2, dy3, dy4 = 0, 0, 0, 0
        rnd1 = getRndSign()*random.random()
        rnd2 = -rnd1
    if verbose:
        print(f' ...trying {part.pid}')

    # Electrons:
    tunables = world.Tunables
    if part.pid == 'e' and part.E > gECEM:
        if verbose:
            print('  ...performing brehms!')
        # new interaction position:
        xi = 0.5
        if halfSteps:
            x = part.x + length*log(2)
        else:
            # random choice from falling exponential distribution, see
            # https://numpy.org/doc/2.1/reference/random/generated/numpy.random.exponential.html
            max_em_dx = tunables.maxNlengthsEM*length
            dx = 10*max_em_dx
            while dx > max_em_dx:
                dx = exponential(length)
            x = min(part.x + dx, world.x2)
            # initial idea; follow the exp:
            # xi = exp(-dx / length)
            # new: follow the cross section:
            xi = sample_vonNeumann_brehmsElEnergyFrac()
            
            if xi > 1:
                print(f'Error! Electrons: Fractional energy of interaction product over one! f={xi}')
        #E1 = xi*part.E
        #E2 = (1-xi)*part.E
        E2 = xi*part.E
        E1 = (1-xi)*part.E
        if verbose:
            print(f'   ...primary E={part.E}, daughter energies: {E1} and {E2}')
        # randomize whether radiated photon goes up or down;)
        if random.random() < 0.5:
            dy1, dy2 = dy2, dy1
        
        p1 = cpart(E1, 'gamma', x, y, y + (dy1 + rnd1)*SFy*length / gamma )
        p2 = cpart(E2, 'e',     x, y, y + (dy2 + rnd2)*SFy*length / gamma * elySF)
        part.xend = x # terminate the parent particle
        #part.interacted = True
        #world.UpdateMaxGen()
        return [p1, p2]

    # Photons
    elif part.pid == 'gamma' and part.E > gECpair:

        if verbose:
            print('  ...performing conversion!')
        xi = 0.5
        if halfSteps:
            x = part.x + length*log(2)
        else:
            # random choice from falling exponential distribution, see
            # https://numpy.org/doc/2.1/reference/random/generated/numpy.random.exponential.html
            max_em_dx = tunables.maxNlengthsEM*length
            dx = 10*max_em_dx
            while dx > max_em_dx:
                dx = exponential(length)
            x = part.x + dx
            if x > world.x2:
                x = world.x2
            # initial idea; follow the exp:
            xi = exp(-dx / length)
            if xi > 1:
                print(f'Error! Photons: Fractional energy of interaction product over one! f={xi}')
            # TODO: xi as a random number drawn from distribution
            # C*(1 - 4/3*x*(1-x)), C = 9/7?
            # TF1 b("b", "9./7.*(1 - 4/3*x*(1-x))", 0, 1);
            # new: follow the xsect
            xi = sample_vonNeumann_pairProduction()

        E1 = xi*part.E
        E2 = (1-xi)*part.E
        p1 = cpart(E1, 'e', x, y, y + (dy1 + rnd1)*SFy*length / gamma * elySF)
        p2 = cpart(E2, 'e', x, y, y + (dy2 + rnd2)*SFy*length / gamma * elySF)
        part.xend = x # terminate the parent particle
        #part.interacted = True
        #world.UpdateMaxGen()
        return [p1, p2]
    
    # decay the pions
    elif part.pid in ('pi', 'Pi') and part.E < ECpiThr:
        ps, xend = twoParticleDecay(part, gamma, world, dy1, rnd1, dy2, rnd2, addSFy)
        # terminate muons and neutrinos:
        if len(ps) == 0:
            return []
        ps[0].xend = world.x2
        ps[1].xend = world.x2
        part.xend = xend # terminate the parent particle
        #part.interacted = True
        #world.UpdateMaxGen()
        return ps
            
    elif part.pid in ('pi', 'Pi', 'p') and part.E >= ECpiThr:
            
            #pions = []
            #newps = []
            if tunables.doNewPhysics:
                if tunables.usePartonFractions:
                    x = sampleHadronicInteractionX(part, length, world, halfSteps, tunables)
                    x1 = sampleGluonPartonFraction()
                    x2 = sampleGluonPartonFraction()
                    world.h1s["partonFractions"].Fill(x1)
                    world.h1s["partonFractions"].Fill(x2)
                    world.h1s["partonsFracProd"].Fill(sqrt(x1*x2))
                    projectile_mass = gmass[part.pid]
                    target_mass = gmass['p']
                    S = pow(projectile_mass, 2) + pow(target_mass, 2) + 2.*part.E*target_mass
                    shat = S*x1*x2
                    sqrtShat = sqrt(shat) if shat > 0 else 0.
                    checkReso = checkResonantEnergy(sqrtShat, world, True)
                    reallydoNewPhysics = checkReso and random.random() < tunables.MZprimeHadXsectFraction
                    if checkReso:
                        world.h1s["doNewPhys"].Fill(1*reallydoNewPhysics)
                        world.h1s["logEforNewPhys"].Fill(log10(part.E) + 9)
                    zprime_products = []
                    Ezprime = 0.
                    if reallydoNewPhysics:
                        pid0, pid1 = getZprimeDecayProducts(tunables)
                        Ezprime = min(part.E, sqrtShat)
                        zpart = cpart(Ezprime, part.pid, x, y, y)
                        gamma_zprime = Ezprime / tunables.MZprime
                        #if verbose:
                        print(f'    ...Zprime resonance! E={part.E:.2f}, mass: {tunables.MZprime:.0f} GeV, Ezprime={Ezprime:.2f} GeV')
                        print(f'       ...parton NP: x1={x1:.4f}, x2={x2:.4f}, sqrt(sHat)={sqrtShat:.2f} GeV, E(Zprime)={Ezprime:.2f} GeV')
                        zprime_products, _ = twoParticleDecay(zpart, gamma_zprime, world, dy1, rnd1, dy2, rnd2, addSFy, pid0, pid1, True, verbose)
    
                    Erem = max(part.E - Ezprime, 0.)
                    if Erem <= gEpsilon:
                        part.xend = x
                        return zprime_products

                    inelasticity = -1
                    while inelasticity > 1 or inelasticity < 0:
                        inelasticity = random.gauss(tunables.Inelasticity, tunables.sigmaInelasticity)
                    pions = genHadrons(part.pid, inelasticity*Erem, gamma, length, x, y, world)
                    proton = cpart(Erem*(1. - inelasticity), 'p', x, y, y)
                    newps = [proton]
                    newps.extend(pions)
                    newps.extend(zprime_products)
                    part.xend = x
                    return newps
                else:
                    Ethr = pow(tunables.MZprime, 2) / (2.*gmass['p'])
                    #if world.debug > 0
                    #print(f'Zprime resonance? E = {part.E:10.0f} GeV = 10^{log10(part.E)+9:.2f} eV, mass: {world.Tunables.MZprime} GeV, Ethr = {Ethr:.0f} GeV = 10^{log10(Ethr)+9:1.2f} eV')
                    if checkResonantEnergy(part.E, world):
                        reallydoNewPhysics = random.random() < tunables.MZprimeHadXsectFraction
                        world.h1s["doNewPhys"].Fill(1*reallydoNewPhysics)
                        world.h1s["logEforNewPhys"].Fill(log10(part.E) + 9)
                        #print(f'  ...realy do new physics? {reallydoNewPhysics}')
                        if reallydoNewPhysics:
                            pid0, pid1 = getZprimeDecayProducts(tunables)
                            print(f'    ...Zprime resonance! E={part.E:.2f}, mass: {tunables.MZprime:.0f} GeV, Ethr={Ethr:.2f} GeV')
                            # recompute gamma factor
                            # care about additional particles produced in the interaction...?!?!?!
                            # add some Feynman x and compute how much energy goes to proton remnants?
                            gamma = part.E / tunables.MZprime
                            #if verbose:
                            print(f'    new physics particle gamma: {gamma:1.3f}')
                            # GOOD, we decay the Zprime right away! ;) no usage of 'x' from the random exp;-)
                            pions, xend = twoParticleDecay(part, gamma, world, dy1, rnd1, dy2, rnd2, addSFy, pid0, pid1, True, verbose)
                            part.xend = xend # terminate the parent particle
                            return pions
                    
            #xi = 1/3.
            #chi = 0.
            x = sampleHadronicInteractionX(part, length, world, halfSteps, tunables)
            #chi = 2.
            #while 1 - xi - chi < 0.:
            #    chi = random.random()
            #if verbose:
            #    print('  ...performing pion production!')
            
            inelasticity = -1
            while inelasticity > 1 or inelasticity < 0:
                inelasticity = random.gauss(tunables.Inelasticity, tunables.sigmaInelasticity)

            #if len(pions) == 0:
            # no new physics genewrated, so generate pions
            pions = genHadrons( part.pid, inelasticity*part.E, gamma, length, x, y, world)
            # keep the same y for the continuing proton or leading proton born in pi interaction:
            proton = cpart(part.E*(1. - inelasticity), 'p', x, y, y)
            newps = [proton]
            newps.extend(pions)
            part.xend = x # terminate the parent particle
            #part.interacted = True
            #world.UpdateMaxGen()
            return newps

    # decay muons
    elif part.pid == 'mu':
        ps, xend = twoParticleDecay(part, gamma, world, dy1, rnd1, dy2, rnd2, addSFy)
        # terminate electron and neutrino:
        if len(ps) == 0:
            return []
        ps[0].xend = world.x2
        ps[1].xend = world.x2
        part.xend = xend # terminate the parent particle
        #part.interacted = True
        #world.UpdateMaxGen()
        return ps
    elif part.pid[0] == 'A':
        # expect nucleus ID of type A56 meaning Fe56:)
        part.xend = part.x
        A = int(part.pid[1:])
        print(f'Splitting primary nucleus to {A} protons!')
        ps = []
        for i in range(0, A):
            ps.append( cpart(part.E / A, 'p', part.x, part.y, part.y) )
        return ps
    else:
        if verbose:
            print('  ...nothing done!') #
    return []

##########################################
# control verbose here!
def PerformInteractionStep(world, particles, randomizeY, halfSteps, verbose = 0):
    newparticles = []
    for p in particles:
        if verbose:
            print(f'...making {p.pid} interact...')
        newparticles.extend(splitParticle(world, p, randomizeY, halfSteps, verbose))
    return newparticles
    
##########################################
def Simulate(doDraw, primary, world, E0, randomizeY, halfSteps):
    print('===> Running the simulation!')
    newparticles = []
    newparticles.append(primary)
    
    np = -1
    istep = -1
    nMax = 1e8

    allparticles = []
    fill_ids = {'e', 'pi', 'Pi', 'p'}
    h1Nx_fill = world.h1Nx.Fill
    processed_particles = 0
    while len(newparticles) > 0 and processed_particles < nMax: # producing particles
        istep = istep + 1
        print(f'step: {istep:3} | total particles count: {processed_particles:11,} | new particles: {len(newparticles):11,}')
        todoparticles = PerformInteractionStep(world, newparticles, randomizeY, halfSteps)
        
        if doDraw:
            allparticles.extend(newparticles)
        processed_particles += len(newparticles)
        newparticles = todoparticles
        for part in newparticles:
            if part.pid in fill_ids:
                # we do not have the xend information at this point
                # so cannot average x and xend...
                h1Nx_fill(part.x - primary.xend)

    print('...done simulating!')
    world.steps = 1*istep
    return allparticles

##########################################
def DrawResults(world, particles, halfSteps):
    lines = []
    can, h2 = world.Draw()
    can.cd()
    print('Drawing particles...')
    h2.Draw()
    drawn = 0
    Ncut = 3e6
    NmaxDraw = 1e8 # must be bigger than Ncut!
    drawFrac = 0.1
    partialDraw = len(particles) > Ncut
    ipart = 0

    # first draw electrons/photons/muons/neutrinos, then pi, p, and Pi for readability.
    pions = []
    protons = []
    cap_pions = []
    other = []
    for part in particles:
        pid = part.pid
        if pid == 'pi':
            pions.append(part)
        elif pid == 'p':
            protons.append(part)
        elif pid == 'Pi':
            cap_pions.append(part)
        else:
            other.append(part)

    draw_particle = DrawParticle
    rand = random.random
    total_particles = len(particles)

    for part in other:
        ipart = ipart + 1
        if (ipart-1) % 1000000 == 0 and ipart > 0:
            print(f'{ipart-1:10,} / {total_particles:10,}; drawn: {drawn:10,}')
        if drawn < NmaxDraw and (drawn < Ncut or rand() < drawFrac):
            line = draw_particle(part, world, halfSteps)
            drawn = drawn + 1
            lines.append(line)

    for group in (pions, protons, cap_pions):
        for part in group:
            ipart = ipart + 1
            if (ipart-1) % 1000000 == 0 and ipart > 0:
                print(f'{ipart-1:10,} / {total_particles:10,}; drawn: {drawn:10,}')
            lines.append(draw_particle(part, world, halfSteps))

    return can, h2, lines, partialDraw

##########################################

def processArgs(argv):

    print(argv)
    if len(argv) > 1 and argv[1] == '-h':
        print(f'Usage: {argv[0]} [logE(eV)=13.5] [iteration=0] [batch=0] [draw=1]')
        return -1, 0, 0, 0

    print(f'*** Running {argv[0]}')
    #E =  5*pow(10, 2) # 500 GeV
    E =  30. # 30 GeV
    if len(argv) > 1:
        Ereq = float(argv[1])
        #if Ereq <= 1000000 and Ereq >= 30:
        E = Ereq
        if E < 21:
            # assuming we got logE
            E = pow(10, E - 9)
        else:
            # assuming we got E in GeV
            E = Ereq
        #else:
        #    print(f'Wrong custom energy E={Ereq} GeV, using default E={E} GeV')
        print(f'Using custom energy             E: {E/1000.:.0f} TeV = 10^{log10(E)+9:1.1f} eV')

    iteration = 0
    if len(argv) > 2:
        req_iteration = int(argv[2])
        if req_iteration >= 0 and req_iteration < 100000:
            print(f'OK, using user-defined iteration : {req_iteration}')
            iteration = req_iteration

    gBatch = False
    if len(argv) > 3:
        reqBatch = int(argv[3])
        if reqBatch > 0:
            print(f'OK, using user-defined batch mode: {reqBatch}')
            gBatch = True
        
    if gBatch:
        ROOT.gROOT.SetBatch(1)

    doDraw = True
    if len(argv) > 4:
        reqDraw = int(argv[4])
        if reqDraw == 0:
            print(f'OK, using user-defined draw mode : {reqDraw}')
            doDraw = reqDraw
   
    return E,iteration,gBatch,doDraw 

##########################################
def makeTags(primary, E0, iteration, useLog = True):
    tag = ''
    if useLog:
        tag = '_{}_logE_{:1.1f}'.format(primary.pid, log10(E0)+9 )
    else:
        tag = '_{}_E{:1.0f}GeV'.format(primary.pid, E0)
    rtag = tag + ''
    tag = tag + '_iter{}'.format(iteration)
    gtag = tag + ''

    ropt = 'recreate'
    if iteration > 0:
        ropt = 'update'
    return tag, rtag, gtag, ropt

#########################################
def doAllDrawing(world, primary, E0, particles, halfSteps, tag, gtag, h1Nx, partCounts):

        can, h2, lines, partialDraw = DrawResults(world, particles, halfSteps)
        if partialDraw:
            gtag = gtag + '_partialDraw'
        print(f'Drawn lines: {len(lines):10,}')
        # draw label
        ###
        muonStr = 'stable muons'
        if world.decayMuons:
            muonStr = 'decayed muons'
        label = ''
        try:
            label = glabel[primary.pid]
        except:
            label = primary.pid
        txt = ROOT.TLatex(0.02, 0.95, 'Primary: {}; E={:1.1f} TeV, particles: {:1.2f}M, steps={:1.0f}, {}'.format(label, E0/1000., len(particles) / 1e6, world.steps, muonStr) )


        #txt = ROOT.TLatex(0.02, 0.95, 'Primary: {}; E={:1.1f} TeV, steps={:1.0f}, muons stable: {}'.format(glabel[primary.pid], E0/1000., world.steps, not world.decayMuons) )
        #txt.SetTextSize(0.04)
        #txt = ROOT.TLatex(0.02, 0.95, 'Primary: {}; E={:1.1f} TeV, particles: {:1.2f}M'.format(glabel[primary.pid], E0/1000., len(particles) / 1e6))
        if world.useDarkStyle:
            txt.SetTextColor(ROOT.kWhite)
        #txt.SetTextSize(0.03)
        txt.SetNDC()
        txt.Draw()

        #xx, yy, dd = 0.70, 0.82, 0.045
        xx, yy, dd = 0.135, 0.825, 0.05
        ptxt = makePtctLabels(xx, yy, dd, partCounts)
        
        stuff.append(ptxt)
        
        can.Update()
        
        canname = 'AirStats'
        statcan = ROOT.TCanvas(canname, canname, 1225, 0, 700, 600)
        statcan.cd()
        h1Nx.SetLineColor(ROOT.kGreen)
        h1Nx.SetLineWidth(2)
        h1Nx.Draw('hist')

        form = '(x > [1])*[0]*( (x-[1])/([2]-[1]) )^( ([2]-[1])/([3]) ) * exp(([2] - x)/[3])'
        pns = 'Nmax', 'X0', 'Xmax', 'lambda'
        fname = 'fit'
        fun = ROOT.TF1(fname, form, h1Nx.GetXaxis().GetXmin(), h1Nx.GetXaxis().GetXmax())
        if world.useDarkStyle:
            fun.SetLineColor(ROOT.kWhite)
        fun.SetLineWidth(2)
        fun.SetLineStyle(2)
        pvs = [h1Nx.GetMaximum()/0.5, 1., h1Nx.GetMean(), 500.]
        #h1.Fit(fname, '', '0')
        for pn,pv in zip(pns,pvs):
            ip = pns.index(pn)
            fun.SetParameter(ip, pv)
            fun.SetParName(ip, pn)
        h1Nx.Fit(fun, '', '0')
        fun.Draw('same')
        adjustStats(h1Nx)
        if world.useDarkStyle:
            h1Nx.GetYaxis().SetAxisColor(ROOT.kWhite)
            h1Nx.GetYaxis().SetLabelColor(ROOT.kWhite)
            h1Nx.GetYaxis().SetTitleColor(ROOT.kWhite)
        stuff.append(txt)
        statcan.Update()

        print('Printing to png and pdf...')
        pngdir = 'pngs/png/'
        pdfdir = 'pdfs/pdf/'

        #can.Print(pdfdir + can.GetName() + gtag + '.pdf')
        can.Print(pngdir + can.GetName() + gtag + '.png')

        statcan.Print(pdfdir + statcan.GetName() + tag + '.pdf')
        statcan.Print(pngdir + statcan.GetName() + tag + '.png')

        stuff.append([can, h2, statcan, lines, txt, fun])

        print('DONE!')
        return can, h2, lines, partialDraw, statcan, txt


##########################################
def spitSomeInfo(primary, E0, particles, world):
    label = ''
    try:
        label = glabel[primary.pid]
    except:
        label = primary.pid

    print('Primary: {}; E={:1.1f} TeV, particles: {:1.2f}M, steps={:1.0f}'.format(label, E0/1000., len(particles) / 1e6, world.steps))
    #print('Primary: {}; E={:1.1f} TeV, particles: {:1.2f}M'.format(glabel[primary.pid], E0/1000., len(particles) / 1e6))

##########################################
