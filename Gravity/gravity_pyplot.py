#!/usr/bin/python
# Wed  1 Sep 08:14:55 CEST 2021

# na pocest meho ucitele doc. RNDr. Jiri Boka, CSc.

# todo: odtransformovat teziste?

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.widgets import Button
from math import sqrt, pow, log, exp, sin, cos, pi, log10, log
import os, sys, getopt

cans = []
stuff = []

########################################################################################

kday = 24*3600. # seconds
kyear = 31556952. # seconds; http://www.kylesconverter.com/time/years-to-seconds
kAU = 149597871e3 # m
kEarthMass = 5.972e24 # kg
kSunMass = 1.989e30 # kgso
kSunName = 'Sun'
kms = 1000. # 1 km/s = 1000 m/s
# grav. const
kappa = 6.67408e-11 # m3 kg-1 s-2

# 3D world:)
kdim = 3
kepsilon = 1.e-2*kAU

SOLAR_CONFIGS = {
    'full-with-doomsday': 'Sun, Mercury, Venus, Earth, Mars, Jupiter, Saturn, Uranus, Neptune, Dooms Day, Pluto',
    'sun-earth': 'Sun, Earth',
    'sun-earth-doomsday-jupiter': 'Sun, Earth, Dooms Day, Jupiter',
    'inner-with-doomsday': 'Sun, Mercury, Venus, Earth, Mars, Dooms Day',
    'full-without-doomsday': 'Sun, Mercury, Venus, Earth, Mars, Jupiter, Saturn, Uranus, Neptune, Pluto',
}
BINARY_CONFIGS = {
    'equal-mass': 'Equal masses, opposite velocities (baseline)',
    'non-equal-mass': 'Non-equal masses, opposite velocities',
}
TERTIARY_CONFIGS = {
    'spiralling-shot-away': 'Spiralling / shot away',
    'mixed-mass-3au': 'Mixed masses (3 AU)',
    'one-percent-change': '1% change (3.01 AU)',
    'heavy-fast': 'Heavy and fast',
    'stable': 'Stable',
    'different-masses': 'Different masses',
    'quasi-stable': 'Quasi stable',
}
SYSTEM_CONFIGS = {
    'solar': 'Solar',
    'binary': 'Binary',
    'tertiary': 'Tertiary',
}

#########################################

def GetDr(x,y):
    dr = 0.
    for xx,yy in zip(x,y):
        dr = dr + pow(xx-yy, 2)
    if dr > 0:
        dr = sqrt(dr)
    return dr


#########################################
def MakeDigitStr(i, digits = 4):
    tag = str(i)
    n = digits
    try: 
        n = int(log10(i))
    except ValueError:
        pass
    if i == 0:
        n = 0
    for i in range(0, digits - n):
        tag = '0' + tag
    return tag

########################################################################################

# planets holder, to make sure they have unique ID etc;-)
class cSystem:
    def __init__(self, name, x0, y0, z0, SF, i = 0, j = 0, cw = 800, ch = 800, printstep = 1000, bgc = 'black', txtc = 'white', interactive = True):
        self.name = name
        self.X0 = x0
        self.Y0 = y0
        self.Z0 = z0
        self.SF = SF

        self.time = 0.
        
        self.bgc = bgc
        self.txtc = txtc
        
        self.planets = []
        self.fig, self.ax = plt.subplots(figsize=(cw / 100., ch / 100.), num=name)
        self.fig.patch.set_facecolor(self.bgc)
        self.ax.set_facecolor(self.bgc)
        self.ax.set_aspect('equal', adjustable='box')
        self.ax.set_xticks([])
        self.ax.set_yticks([])
        self.scaleLine = None
        self.AUtxt = None
        self.timer = None
        self.legend = None
        
        self.iteration = 0
        self.printstep = printstep
        self.interactive = interactive
        self.drawstep = max(1, min(5, self.printstep)) if interactive else printstep
        self.running = True
        self.paused = False
        self.play_pause_button = None
        self.stop_button = None
        if self.interactive:
            self.fig.subplots_adjust(bottom=0.14)

    def Inc(self, dt):
        self.iteration = self.iteration + 1
        self.time = self.time + dt

    def SetupControls(self):
        if not self.interactive or self.play_pause_button is not None:
            return
        play_pause_ax = self.fig.add_axes([0.02, 0.02, 0.04, 0.03])
        stop_ax = self.fig.add_axes([0.07, 0.02, 0.04, 0.03])

        self.play_pause_button = Button(play_pause_ax, '||', color='lightgreen', hovercolor='palegreen')
        self.stop_button = Button(stop_ax, '■', color='lightcoral', hovercolor='mistyrose')

        self.play_pause_button.on_clicked(self.OnTogglePlayPause)
        self.stop_button.on_clicked(self.OnStop)

    def OnTogglePlayPause(self, _event):
        if self.running:
            self.paused = not self.paused
            if self.paused:
                self.play_pause_button.label.set_text('▶')
            else:
                self.play_pause_button.label.set_text('||')

    def OnStop(self, _event):
        self.running = False
        self.paused = False
        if self.play_pause_button is not None:
            self.play_pause_button.label.set_text('▶')

    def IsFigureAlive(self):
        return plt.fignum_exists(self.fig.number)

    def WaitWhilePaused(self):
        while self.interactive and self.running and self.paused:
            if not self.IsFigureAlive():
                self.running = False
                return False
            plt.pause(0.05)
        return self.running and self.IsFigureAlive()

    def CheckUniquePlanetsNamesOK(self, planets):
        ip1 = -1
        for p1 in self.planets:
            ip1 = ip1 + 1
            ip2 = -1
            for p2 in self.planets:
                ip2 = ip2 + 1
                if ip2 <= ip1:
                    continue
                if p1.name == p2.name:
                    return False
                if p1.pid == p2.pid:
                    return False
        return True


    def Print(self):
        for planet in self.planets:
            planet.Print()
        return
    
    def DrawPlanetTrack(self, planet):
        planet.Draw(self.SF, self.ax, draw_trail=(planet.name != kSunName))
        return
    
    # set planets and draw the universe:
    def SetPlanets(self, planets):
        self.planets = planets
        return

    def DrawTimer(self):
        stime = ''
        if self.time < kyear:
            stime = '{:.0f} days'.format(self.time / kday)
        else:
            stime = '{:.1f} years'.format(self.time / kyear)
        if self.timer is None:
            self.timer = self.ax.text(0.03, 0.97, stime, color=self.txtc, fontsize=11,
                                      transform=self.ax.transAxes, ha='left', va='top')
        else:
            self.timer.set_text(stime)
    
    def DrawUniverse(self):
        if not self.IsFigureAlive():
            self.running = False
            return
        self.SetupControls()
        self.ax.clear()
        self.ax.set_facecolor(self.bgc)
        self.ax.set_aspect('equal', adjustable='box')
        self.ax.set_xticks([])
        self.ax.set_yticks([])
        self.SetPlotLimits()

        legend_handles = []
        for p in self.planets:
            legend_handles.append(
                Line2D([0], [0], marker='o', linestyle='None', markersize=6,
                       markerfacecolor=p.mcol, markeredgecolor=p.mcol, label=p.name)
            )
        self.legend = self.ax.legend(handles=legend_handles, loc='lower right',
                                     facecolor=self.bgc, edgecolor=self.txtc, fontsize=8)
        for text in self.legend.get_texts():
            text.set_color(self.txtc)

        dx = 0.45
        dy = -0.45
        lx1,ly1,lx2,ly2 = self.X0/self.SF  + 1.*kAU/self.SF - dx, self.Y0/self.SF + dy, self.X0/self.SF - dx, self.Y0/self.SF + dy
        self.scaleLine = self.ax.plot([lx1, lx2], [ly1, ly2], color=self.txtc, linewidth=2)[0]
        ddy = 0.01
        self.AUtxt = self.ax.text(lx2, ly1 + ddy, '1 AU', color=self.txtc, fontsize=10)

        for p in self.planets:
            p.Draw(self.SF, self.ax, draw_trail=(p.name != kSunName))

        self.DrawTimer()
        if self.interactive:
            self.fig.canvas.draw()
            self.fig.canvas.flush_events()
            plt.pause(0.001)

    def SetPlotLimits(self):
        x0 = self.X0 / self.SF
        y0 = self.Y0 / self.SF
        max_r = 0.
        for p in self.planets:
            if p.R > max_r:
                max_r = p.R
        half_range = max(1.0, 1.15 * max_r / self.SF)
        self.ax.set_xlim(x0 - half_range, x0 + half_range)
        self.ax.set_ylim(y0 - half_range, y0 + half_range)
    
    def DrawTracks(self):
        if not self.running or not self.IsFigureAlive():
            self.running = False
            return
        for planet in self.planets:
            self.DrawPlanetTrack(planet)
        self.DrawTimer()
        if self.interactive and self.iteration % self.drawstep == 0:
            self.fig.canvas.draw()
            self.fig.canvas.flush_events()
            plt.pause(0.001)
        return


########################################################################################
# we assume circular motion, so the velocity is perp. to diameter vector
class cPlanet:
    def __init__(self, name, pid,  X0, Y0, Z0, mass, v0, R, theta, phi, mcol, mst = 20, msz = 0.3):
        self.name = name
        self.pid = pid
        self.mass = mass
        self.v0 = v0
        self.R = R
        self.theta = theta 
        self.phi = phi
        self.mcol = mcol
        self.mst = mst
        self.msz = msz

        self.time = 0.
        self.timePrinted = False
        
        self.lines = []
        self.markers = []
        self.marker_artist = None
        self.trail_artist = None
        self.trail_x = []
        self.trail_y = []

        self.x = [X0 + self.R*cos(self.phi)*sin(self.theta),
                  Y0 + self.R*sin(self.phi)*sin(self.theta),
                  Z0 + self.R*cos(self.theta)]

        # initial position for period extraction
        self.x0 = [1.*self.x[0], 1.*self.x[1], 1.*self.x[2], ]
        
        # perp vector to initial R:
        self.v = [-self.v0*sin(self.phi)*sin(self.theta),
                  +self.v0*cos(self.phi)*sin(self.theta),
                  0.]
        self.oldx = [0., 0., 0.]
        self.Archive()
        self.Print()
        
    def GetR2(self):
        R2 = 0.
        for i in range(0,kdim):
            R2 = R2 + pow(self.x[i], 2)
        return R2
            
    def X(self):
        self.x[0] = self.R*cos(self.phi)*sin(self.theta)
        return self.x[0]
    def Y(self):
        self.x[1] = self.R*sin(self.phi)*sin(self.theta)
        return self.x[1]
    def Z(self):
        self.x[2] = self.R*cos(self.theta)
        return self.x[2]

    def Print(self):
        print('{} id={} m={} x={} y={} z={} AU; vx={} vy={} vz={} km/s'.format(self.name, self.pid, self.mass,
                                                                               self.x[0]/kAU, self.x[1]/kAU, self.x[2]/kAU,
                                                                               self.v[0]/kms, self.v[1]/kms, self.v[2]/kms) )
        return

    def MakeMarker(self, SF):
        mark = (self.x[0] / SF, self.x[1] / SF, max(5., 35. * self.msz), self.mcol)
        return mark
    
    def Draw(self, SF, ax, draw_trail = True):
        x = self.x[0] / SF
        y = self.x[1] / SF
        if self.marker_artist is None:
            _, _, msz, mcol = self.MakeMarker(SF)
            self.marker_artist = ax.plot([x], [y], marker='o', linestyle='None',
                                         markersize=msz, color=mcol)[0]
            if draw_trail:
                self.trail_x = [x]
                self.trail_y = [y]
                self.trail_artist = ax.plot(self.trail_x, self.trail_y, color=self.mcol,
                                            linewidth=1.0, alpha=0.8)[0]
            return

        self.marker_artist.set_data([x], [y])
        if draw_trail and self.trail_artist is not None:
            self.trail_x.append(x)
            self.trail_y.append(y)
            self.trail_artist.set_data(self.trail_x, self.trail_y)
        
    def Archive(self):
        for i in range(0, kdim):
            self.oldx[i] = 1.*self.x[i]
        return
    
    def RecomputePolar(self):
        self.Archive()
        self.R = self.GetR2()
        if self.R > 0:
            self.R = sqrt(self.R)
        
        # not needed so far?
        # TODO!!!
        # tantheta = 
              
        return self.R, self.theta, self.phi
        
    def RecomputeCartesian(self):
        self.Archive()
        x,y,z = self.X(), self.Y(), self(Z)
        return x,y,z

   # use velocity in radial coors?


########################################################################################
# https://nssdc.gsfc.nasa.gov/planetary/factsheet/
# https://nssdc.gsfc.nasa.gov/planetary/factsheet/planet_table_ratio.html

def MakeSolarSystem(cw, ch, printstep, interactive = True, solarConfig = 'full-with-doomsday'):

    # phi's are random
    # theta is 0

    relSF = 25 #120 # 40 ,120, 7...
    SF = relSF * kAU
    
    X0 = relSF/2.*kAU
    Y0 = relSF/2.*kAU
    Z0 = 0.0*kAU
    
    system = cSystem("Solar", X0, Y0, Z0, SF, 0, 0, cw, ch, printstep, interactive=interactive)
    
    theta = pi/2.
    
    # the Sun
    Sun = cPlanet(kSunName, 0, X0, Y0, Z0, kSunMass, 0.*kms, 0*kAU, theta, 0., 'yellow', 20)


    """
    Mercury = cPlanet('Mercury', 1, X0, Y0, Z0, 0.0553*kEarthMass, 29.4*kms, 0.387*kAU, theta,  pi/4, ROOT.kWhite, 20)
    Venus   = cPlanet('Venus',   2, X0, Y0, Z0, 0.815*kEarthMass,  21.8*kms,  0.723*kAU, theta, -pi/4, ROOT.kOrange, 20)
    Earth   = cPlanet('Earth',   3, X0, Y0, Z0,       kEarthMass,  18.5*kms,  1.000*kAU, theta,  pi/4, ROOT.kGreen+2, 20)
    Mars    = cPlanet('Mars',    4, X0, Y0, Z0, 0.107*kEarthMass,  15.*kms,  1.520*kAU, theta, -pi/2, ROOT.kRed+1, 20)

    # outer:
    Jupiter = cPlanet('Jupiter', 5, X0, Y0, Z0, 317.8*kEarthMass, 8.1*kms,  5.20*kAU, theta,  pi/3, ROOT.kPink, 20)
    Saturn  = cPlanet('Saturn',  6, X0, Y0, Z0,  95.2*kEarthMass,  6.*kms,    9.58*kAU, theta, -pi/3, ROOT.kMagenta, 20)
    Uranus  = cPlanet('Uranus',  7, X0, Y0, Z0,  14.5*kEarthMass,  4.2*kms, 19.20*kAU, theta,  pi,   ROOT.kBlue, 20)
    Neptune = cPlanet('Neptune', 8, X0, Y0, Z0,  17.1*kEarthMass,  3.4*kms, 30.05*kAU, theta, -pi,   ROOT.kCyan, 20)
    Pluto = cPlanet('Pluto',     9, X0, Y0, Z0,  0.0025*kEarthMass,2.9*kms, 39.48*kAU, theta, -pi,   ROOT.kCyan+2, 20)
    """

        
    # inner:
    Mercury = cPlanet('Mercury', 1, X0, Y0, Z0, 0.0553*kEarthMass, 47.4*kms, 0.387*kAU, theta,  pi/4, 'white', 20)
    Venus   = cPlanet('Venus',   2, X0, Y0, Z0, 0.815*kEarthMass,  35.0*kms,  0.723*kAU, theta, -pi/4, 'orange', 20)
    Earth   = cPlanet('Earth',   3, X0, Y0, Z0,       kEarthMass,  29.8*kms,  1.000*kAU, theta,  pi/4, 'limegreen', 20)
    Mars    = cPlanet('Mars',    4, X0, Y0, Z0, 0.107*kEarthMass,  24.1*kms,  1.520*kAU, theta, -pi/2, 'red', 20)

    DoomsDay  = cPlanet('Dooms Day',    -1, X0, Y0, Z0, 0.5*kEarthMass,  42.*kms,  0.8*kAU, theta, 3*pi/2, 'gray', 20)

    # outer:
    Jupiter = cPlanet('Jupiter', 5, X0, Y0, Z0, 317.8*kEarthMass, 13.1*kms,  5.20*kAU, theta,  pi/3, 'pink', 20)
    Saturn  = cPlanet('Saturn',  6, X0, Y0, Z0,  95.2*kEarthMass,  9.7*kms,    9.58*kAU, theta, -pi/3, 'magenta', 20)
    Uranus  = cPlanet('Uranus',  7, X0, Y0, Z0,  14.5*kEarthMass,  6.8*kms, 19.20*kAU, theta,  pi,   'blue', 20)
    Neptune = cPlanet('Neptune', 8, X0, Y0, Z0,  17.1*kEarthMass,  5.4*kms, 30.05*kAU, theta, -pi,   'cyan', 20)
    Pluto = cPlanet('Pluto',     9, X0, Y0, Z0,  0.0025*kEarthMass,4.7*kms, 39.48*kAU, theta, -pi,   'deepskyblue', 20)

    

    if solarConfig == 'sun-earth':
        planets = [Sun, Earth]
    elif solarConfig == 'sun-earth-doomsday-jupiter':
        planets = [Sun, Earth, DoomsDay, Jupiter]
    elif solarConfig == 'inner-with-doomsday':
        planets = [Sun, Mercury, Venus, Earth, Mars, DoomsDay]
    elif solarConfig == 'full-without-doomsday':
        planets = [Sun, Mercury, Venus, Earth, Mars, Jupiter, Saturn, Uranus, Neptune, Pluto]
    else:
        planets = [Sun, Mercury, Venus, Earth, Mars, Jupiter, Saturn, Uranus, Neptune, DoomsDay, Pluto]

    system.SetPlanets(planets)
    allok = system.CheckUniquePlanetsNamesOK(planets)
    print('System planet names are OK: {}'.format(allok))
    
    return system


########################################################################################
def MakeBinary(cw, ch, printstep, interactive = True, binaryConfig = 'equal-mass'):

    # phi's are random
    # theta is 0

    relSF = 2.
    SF = relSF * kAU
    
    X0 = relSF/2.*kAU
    Y0 = relSF/2.*kAU
    Z0 = 0.0*kAU
    
    system = cSystem("Binary", X0, Y0, Z0, SF, 400, 0, cw, ch, printstep, interactive=interactive)
    
    theta = pi/2.
    
    if binaryConfig == 'equal-mass':
        Sun1 = cPlanet('Sun1', 0, X0, Y0, Z0, 1.*kSunMass,  20.*kms, 0.5*kAU, theta, -pi/2, 'red', 20, 0.3)
        Sun2 = cPlanet('Sun2', 1, X0, Y0, Z0, 1.*kSunMass,  20.*kms, 0.5*kAU, theta, +pi/2, 'blue', 20, 0.3)
    elif binaryConfig == 'non-equal-mass':
        Sun1 = cPlanet('Sun1', 0, X0, Y0, Z0, 1.*kSunMass,  20.*kms, 0.5*kAU, theta, -pi/2, 'red', 20, 0.3)
        Sun2 = cPlanet('Sun2', 1, X0, Y0, Z0, 1.1*kSunMass, 20.*kms, 0.5*kAU, theta, +pi/2, 'blue', 20, 0.3)
    else:
        Sun1 = cPlanet('Sun1', 0, X0, Y0, Z0, 1.*kSunMass,  20.*kms, 0.5*kAU, theta, -pi/2, 'red', 20, 0.3)
        Sun2 = cPlanet('Sun2', 1, X0, Y0, Z0, 1.*kSunMass,  20.*kms, 0.5*kAU, theta, +pi/2, 'blue', 20, 0.3)

    planets = [Sun1, Sun2]

    system.SetPlanets(planets)
    allok = system.CheckUniquePlanetsNamesOK(planets)
    print('System planet names are OK: {}'.format(allok))
    
    return system



########################################################################################
def MakeTertiary(cw, ch, printstep, interactive = True, tertiaryConfig = 'one-percent-change'):

    # phi's are random
    # theta is 0

    relSF = 25./2
    SF = relSF * kAU
    
    X0 = relSF/2.*kAU
    Y0 = relSF/2.*kAU
    Z0 = 0.0*kAU
    
    system = cSystem("Tertiary", X0, Y0, Z0, SF, 800, 0, cw, ch, printstep, interactive=interactive)
    
    theta = pi/2.

    # all sun ID's must be different!!
    
    if tertiaryConfig == 'spiralling-shot-away':
        Sun1 = cPlanet('Sun1', 0, X0, Y0, Z0, 1.*kSunMass, 12.*kms, 5*kAU, theta, -pi/2, 'red', 20, 0.3)
        Sun2 = cPlanet('Sun2', 1, X0, Y0, Z0, 1.*kSunMass, 10.*kms, 5*kAU, theta, +pi/2, 'blue', 20, 0.3)
        Sun3 = cPlanet('Sun3', 2, X0, Y0, Z0, 1.*kSunMass, 2.*kms, 1.*kAU, theta, pi, 'white', 20, 0.3)
    elif tertiaryConfig == 'mixed-mass-3au':
        Sun1 = cPlanet('Sun1', 0, X0, Y0, Z0, 1.*kSunMass, 12.*kms, 5*kAU, theta, -pi/2, 'red', 20, 0.3)
        Sun2 = cPlanet('Sun2', 1, X0, Y0, Z0, 1.1*kSunMass, 10.*kms, 3*kAU, theta, +pi/2, 'blue', 20, 0.3)
        Sun3 = cPlanet('Sun3', 2, X0, Y0, Z0, 1.*kSunMass, 2.*kms, 1.*kAU, theta, pi, 'white', 20, 0.3)
    elif tertiaryConfig == 'heavy-fast':
        Sun1 = cPlanet('Sun1', 0, X0, Y0, Z0, 2.*kSunMass, 24.*kms, 5*kAU, theta, -pi/2, 'red', 20, 0.3)
        Sun2 = cPlanet('Sun2', 1, X0, Y0, Z0, 2.*kSunMass, 18.*kms, 3.0*kAU, theta, +pi/2, 'blue', 20, 0.3)
        Sun3 = cPlanet('Sun3', 2, X0, Y0, Z0, 2.*kSunMass, 21.*kms, 1.*kAU, theta, pi, 'white', 20, 0.3)
    elif tertiaryConfig == 'stable':
        Sun1 = cPlanet('Sun1', 0, X0, Y0, Z0, 2.*kSunMass, 14.*kms, 3*kAU, theta, -2*pi/3, 'red', 20, 0.3)
        Sun2 = cPlanet('Sun2', 1, X0, Y0, Z0, 2.*kSunMass, 14.*kms, 3.*kAU, theta, +2*pi/3, 'blue', 20, 0.3)
        Sun3 = cPlanet('Sun3', 2, X0, Y0, Z0, 2.*kSunMass, 14.*kms, 3.*kAU, theta, 0*pi, 'white', 20, 0.3)
    elif tertiaryConfig == 'different-masses':
        Sun1 = cPlanet('Sun1', 0, X0, Y0, Z0, 2.1*kSunMass, 14.*kms, 3*kAU, theta, -2*pi/3, 'red', 20, 0.3)
        Sun2 = cPlanet('Sun2', 1, X0, Y0, Z0, 2.*kSunMass, 14.*kms, 3.*kAU, theta, +2*pi/3, 'blue', 20, 0.3)
        Sun3 = cPlanet('Sun3', 2, X0, Y0, Z0, 1.9*kSunMass, 14.*kms, 3.*kAU, theta, 0*pi, 'white', 20, 0.3)
    elif tertiaryConfig == 'quasi-stable':
        Sun1 = cPlanet('Sun1', 0, X0, Y0, Z0, 2.*kSunMass, 18.*kms, 3.*kAU, theta, -2*pi/3, 'red', 20, 0.3)
        Sun2 = cPlanet('Sun2', 1, X0, Y0, Z0, 2.*kSunMass, 18.*kms, 3.*kAU, theta, +2*pi/3, 'blue', 20, 0.3)
        Sun3 = cPlanet('Sun3', 2, X0, Y0, Z0, 2.*kSunMass, 18.*kms, 3.*kAU, theta, 0*pi, 'white', 20, 0.3)
    else:
        Sun1 = cPlanet('Sun1', 0, X0, Y0, Z0, 1.*kSunMass, 12.*kms, 5*kAU, theta, -pi/2, 'red', 20, 0.3)
        Sun2 = cPlanet('Sun2', 1, X0, Y0, Z0, 1.1*kSunMass, 10.*kms, 3.01*kAU, theta, +pi/2, 'blue', 20, 0.3)
        Sun3 = cPlanet('Sun3', 2, X0, Y0, Z0, 1.*kSunMass, 2.*kms, 1.*kAU, theta, pi, 'white', 20, 0.3)


    planets = [Sun1, Sun2, Sun3]

    system.SetPlanets(planets)
    allok = system.CheckUniquePlanetsNamesOK(planets)
    print('System planet names are OK: {}'.format(allok))
    
    return system


########################################################################################        
# beware, some physics here;-)

def GetForce(p1, p2, debug = 0):
    # force
    f = [0., 0., 0.]
    # R^2
    dR2 = 0.
    # vector R
    vect = [0., 0., 0.]
    for i in range(0,kdim):
        dR2 = dR2 + pow(p1.x[i] - p2.x[i], 2)
        vect[i] = -p1.x[i] + p2.x[i]
    if dR2 > 0:
        # todo: make sure the attractive force;-)
        # F ~ 1/dR^2, direction: F ~ R / dR^3, dR^3 = dR2^(3/2)
        if debug:
            print('dR: AU', sqrt(dR2) / kAU)
            print('vect: {}, {}, {} AU'.format(vect[0]/kAU, vect[1]/kAU, vect[2]/kAU))
        for i in range(0,kdim):
            if debug:
                print('m1={}, m2={} kappa*m1*m2={} kappa*m1*m2/dR2={}'.format(p1.mass, p2.mass, kappa * p1.mass * p2.mass, 1. / dR2 * kappa * p1.mass * p2.mass ))
            ### CORE PHYSICS
            f[i] = vect[i] / pow(dR2, 3./2.) * kappa * p1.mass * p2.mass
        if debug:
            print('force: {}, {}, {} MZ', f[0]/kEarthMass, f[1]/kEarthMass, f[2]/kEarthMass, )
    else:
        print('ERROR getting the force!')
    return f

########################################################################################
def ComputeForceVect(planet, planets):
    f = [0., 0., 0]
    for p in planets:
        if p.pid == planet.pid:
            continue
        force = GetForce(planet, p)
        for i in range(0, kdim):
            ### CORE superposition of forces
            f[i] = f[i] + force[i]
    
    return f

########################################################################################
def MakeStep(planet, system, dt, debug = 0):
    if debug:
        print('-------------- MakeStep {} --------------'.format(planet.name))
    F = ComputeForceVect(planet, system.planets)
    if debug:
        print('original v: {}, {}, {} km/s'.format(planet.v[0]/kms, planet.v[1]/kms, planet.v[2]/kms) )
    dp = [0., 0., 0.]
    for i in range(0, kdim):
        # Mr. Newton
        ### CORE PHYSICS
        dp[i] = F[i]*dt
        if debug:
            print('   dp{} = {}'.format(i, dp[i]))
        # dx = v*dt
        ### CORE PHYSICS
        ### TODO!!!
        #planet.x[i] = planet.x[i] + planet.v[i]*dt + dp[i]*dt/planet.mass
        #planet.v[i] = planet.v[i] + dp[i]/planet.mass
        # better"
        planet.v[i] = planet.v[i] + dp[i] / planet.mass
        planet.x[i] = planet.x[i] +  planet.v[i]*dt

    ###!!! planet.RecomputePolar()
    # and if use above, remove next line!
    planet.Archive()
    planet.time = planet.time + dt
    
    if planet.name != kSunName and not planet.timePrinted and GetDr(planet.x, planet.x0) < kepsilon and planet.time > 10*kday:
        # Wow, we have a revolution!
        T = planet.time / (24*3600.)
        print('planet {} T={} days'.format(planet.name, T))
        planet.timePrinted = True
    
    if debug:
        print('updated v: {}, {}, {} km/s'.format(planet.v[0]/kms, planet.v[1]/kms, planet.v[2]/kms) )
    return

########################################################################################

def MovePlanets(system, dt, debug = 0):
    for planet in system.planets:
        MakeStep(planet, system, dt)
        if debug:
            planet.Print()
    system.Inc(dt)
    #print('iteration: {}'.format(system.iteration))

########################################################################################
########################################################################################
########################################################################################

# https://www.tutorialspoint.com/python/python_command_line_arguments.htm
def main(argv):
    #if len(sys.argv) > 1:
    #  foo = sys.argv[1]

    ### https://www.tutorialspoint.com/python/python_command_line_arguments.htm
    ### https://pymotw.com/2/getopt/
    ### https://docs.python.org/3.1/library/getopt.html
    gBatch = False
    gTag=''
    gSolarConfig = 'full-with-doomsday'
    gBinaryConfig = 'equal-mass'
    gTertiaryConfig = 'one-percent-change'
    gSystemType = 'solar'
    print(argv[1:])
    try:
        cliArgs = argv[1:]
        if len(cliArgs) > 1 and not cliArgs[0].startswith('-'):
            cliArgs = argv[2:]
        # options that require an argument should be followed by a colon (:).
        opts, args = getopt.getopt(
            cliArgs,
            'hbt:c:s:B:T:',
            ['help','batch','tag=','solar-config=','system=','binary-config=','tertiary-config=']
        )

        print('Got options:')
        print(opts)
        print(args)
    except getopt.GetoptError:
        print('Parsing...')
        print ('Command line argument error!')
        print('{:} [ -h -b --batch -tTag --tag="MyCoolTag" -cCfg --solar-config="{}" -sType --system="{}" -BBin --binary-config="{}" -TTer --tertiary-config="{}"]]'.format(
            argv[0], '|'.join(SOLAR_CONFIGS.keys()), '|'.join(SYSTEM_CONFIGS.keys()),
            '|'.join(BINARY_CONFIGS.keys()), '|'.join(TERTIARY_CONFIGS.keys())))
        sys.exit(2)
    for opt,arg in opts:
        print('Processing command line option {} {}'.format(opt,arg))
        if opt == '-h':
            print('{:} [ -h -b --batch -tTag --tag="MyCoolTag" -cCfg --solar-config="{}" -sType --system="{}" -BBin --binary-config="{}" -TTer --tertiary-config="{}"]'.format(
                argv[0], '|'.join(SOLAR_CONFIGS.keys()), '|'.join(SYSTEM_CONFIGS.keys()),
                '|'.join(BINARY_CONFIGS.keys()), '|'.join(TERTIARY_CONFIGS.keys())))
            sys.exit()
        elif opt in ("-b", "--batch"):
            gBatch = True
        elif opt in ("-t", "--tag"):
            gTag = arg
            print('OK, using user-defined histograms tag for output pngs {:}'.format(gTag,) )
        elif opt in ("-c", "--solar-config"):
            if arg not in SOLAR_CONFIGS:
                print('Unknown solar config "{}". Available: {}'.format(arg, ', '.join(SOLAR_CONFIGS.keys())))
                sys.exit(2)
            gSolarConfig = arg
        elif opt in ("-s", "--system"):
            if arg not in SYSTEM_CONFIGS:
                print('Unknown system "{}". Available: {}'.format(arg, ', '.join(SYSTEM_CONFIGS.keys())))
                sys.exit(2)
            gSystemType = arg
        elif opt in ("-B", "--binary-config"):
            if arg not in BINARY_CONFIGS:
                print('Unknown binary config "{}". Available: {}'.format(arg, ', '.join(BINARY_CONFIGS.keys())))
                sys.exit(2)
            gBinaryConfig = arg
        elif opt in ("-T", "--tertiary-config"):
            if arg not in TERTIARY_CONFIGS:
                print('Unknown tertiary config "{}". Available: {}'.format(arg, ', '.join(TERTIARY_CONFIGS.keys())))
                sys.exit(2)
            gTertiaryConfig = arg

    if gBatch:
        plt.ioff()
    else:
        plt.ion()

    print('*** Settings:')
    print('tag={:}, batch={:}, system={:}, solarConfig={:}, binaryConfig={:}, tertiaryConfig={:}'.format(
        gTag, gBatch, gSystemType, gSolarConfig, gBinaryConfig, gTertiaryConfig))

    # STEERING !
    cw = 798
    ch = 799
    printstep = 100
    dt = 0.05*kday #0.1*kday
    Nsteps = 3*30000 # 12000
    
    if gSystemType == 'binary':
        systems = [MakeBinary(cw, ch, printstep, interactive=(not gBatch), binaryConfig=gBinaryConfig)]
    elif gSystemType == 'tertiary':
        systems = [MakeTertiary(cw, ch, printstep, interactive=(not gBatch), tertiaryConfig=gTertiaryConfig)]
    else:
        systems = [MakeSolarSystem(cw, ch, printstep, interactive=(not gBatch), solarConfig=gSolarConfig)]

    for system in systems:
        system.Print()
        system.DrawUniverse()

    for istep in range(0, Nsteps):
        has_running_system = False
        for system in systems:
            if not system.running:
                continue
            has_running_system = True
            if not system.WaitWhilePaused():
                continue
            MovePlanets(system, dt)
            system.DrawTracks()
        if not has_running_system:
            break

    # more steps for the tertiry system:
    for istep in range(Nsteps, 1*Nsteps):
        has_running_system = False
        for system in systems[-1:]:
            if not system.running:
                continue
            has_running_system = True
            if not system.WaitWhilePaused():
                continue
            MovePlanets(system, dt)
            system.DrawTracks()
        if not has_running_system:
            break

            
    stuff.append(systems)

    for system in systems:
        system.fig.savefig('final_' + system.name + '.png', dpi=120)
    
    if not gBatch:
        plt.show()
    return

###################################
###################################
###################################

if __name__ == "__main__":
    # execute only if run as a script"
    main(sys.argv)
    
###################################
###################################
###################################

