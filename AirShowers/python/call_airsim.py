#!/usr/bin/python


from airsim import *

##########################################

def simulate(argv):

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    dirs = ['pngs/png', 'pdfs/pdf']
    for dir in dirs:
        os.system(f'mkdir -p {os.path.join(base_dir, dir)}')
    
    E,iteration,gBatch,doDraw = processArgs(argv)
    if E < 0:
        return 1

    # Primary particle energy!
    E0 = E*gGeV #1e14*geV
    primaryPID = 'p'
    randomizeY = True
    halfSteps = False

    ROOT.gStyle.SetOptTitle(0)
    SetMyStyle()
    world = cworld()

    x, y = 0.*gkm, 0.*gm
    yend = 0*gm # dummy
    primary = cpart(E0, primaryPID, x, y, yend)
    tag, rtag, gtag, ropt = makeTags(primary, E0, iteration)

    world.decayMuons = False
    world.makeOutHistos(iteration, rtag, ropt, os.path.join(base_dir, 'simulated/root/'))
    
    # Simulate!
    particles = Simulate(doDraw, primary, world, E0, randomizeY, halfSteps)

    # get/make some stuff needed
    print('Getting some stats...')
    jmax,maxx    = getMaxX(particles)

    # fill histogrammes
    print('Counting drawn particles...')
    partCounts = {}
    for pid in glabel:
        partCounts[pid] = 0
    for part in particles:
        pid = part.pid
        partCounts[pid] = partCounts[pid] + 1


    for pid in partCounts:
        print(f'{pid:6}: {partCounts[pid]:10,}')
    spitSomeInfo(primary, E0, particles, world)
    if doDraw:
        can, h2, lines, partialDraw, statcan, txt = doAllDrawing(world, primary, E0, particles, halfSteps, tag, gtag, world.h1Nx, partCounts)
        stuff.append([can, h2, lines, partialDraw, statcan, txt])
    
    world.outfile.Write()
    
    #if doDraw and not gBatch:
    #    ROOT.gApplication.Run()
    
    world.outfile.Close()
    
   
    return 0

###################################
###################################
###################################
