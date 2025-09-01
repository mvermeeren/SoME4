from manim import *

config.background_color = "#080833"
config.media_width = "70%"
config.verbosity = "WARNING"
config.tex_template = TexFontTemplates.venturis_adf_fourier_it

class Tracker():
    def __init__(self,t,x,c,rho,rho2,rank, type="c",):
        self.x = x
        self.t = t
        self.c = c
        self.rho = rho # rho and rho2 same for characteristics
        self.rho2 = rho2 # left resp right density for shocks
        self.type = type
        self.xhistory = [x]
        self.thistory = [t]
        self.rank = rank

    def increment(self,dt):
        self.t += dt
        self.x += self.c*dt
        self.xhistory += [self.x]
        self.thistory += [self.t]   
        
    def interpolate(self, t):
        i = 0
        while  i < len(self.thistory) and self.thistory[i] <= t:
            i += 1
        if i>0 and i < len(self.thistory):
            x = ((self.thistory[i]-t)*self.xhistory[i-1] + (t-self.thistory[i-1])*self.xhistory[i])/(self.thistory[i]-self.thistory[i-1])
        else:
            return None
        return x


class TrafficScene(Scene):
    def TexTransform(self, Mob1, Mob2, write_time=1, wait=1):
        e = MathTex("=").rotate(PI/2).next_to(Mob1,DOWN, buff=.2)
        Mob2.next_to(e,DOWN, buff=.2)
        self.play(Indicate(Mob1,scale_factor=1,rate_func=linear))
        self.play(Write(VGroup(e,Mob2)), run_time=write_time)
        self.wait(wait)
        self.play(
            FadeOut(Mob1,e),
            Mob2.animate.move_to(Mob1.get_center())
        )
        return Mob2

    def get_heli(self, axes, s_tracker):
        body = Intersection(Circle(),Square().shift(.2*UP),fill_opacity=1).set_color(YELLOW)
        window = Square().shift(UP+LEFT)
        window = Intersection(window,body,fill_opacity=1).scale(.9,about_point=[0,0,0]).set_color(BLUE)
        tail = Polygon([0,.9,0],[2.4,.9,0],[2.8,1.5,0],[3,1.5,0],[2.8,.6,0],[3,.2,0],[2.8,.2,0],[2.4,.5,0],[1.5,.5,0],[0,-.8,0],
                       fill_opacity=1,stroke_width=0).set_color(YELLOW)
        rotor = VGroup(Polygon([-2.5,1.4,0],[-2.5,1.35,0],[0,1.2,0],[2.5,1.35,0],[2.5,1.4,0],stroke_width=0),
                       Polygon([-.15,1,0],[-.1,1.5,0],[.1,1.5,0],[.15,1,0],stroke_width=0)
                ).set_opacity(1).set_color(GRAY_B)
        tailrotor = Circle(radius=.4,fill_opacity=.7,stroke_width=0).set_color(GRAY_B).move_to([2.6,.7,0])
        skids = Polygon([-.8,-.9,0],[-.8,-1,0],[.8,-1,0],[.8,-.9,0],
                        [.5,-.9,0],[.5,-.65,0],[.4,-.65,0],[.4,-.9,0],
                        [-.4,-.9,0],[-.4,-.65,0],[-.5,-.65,0],[-.5,-.9,0],
                        fill_opacity=1,stroke_width=0).set_color(GRAY_B)
        heli = VGroup(
            body,window,tail,rotor,skids,tailrotor
        )
        heli.scale(.2).move_to(axes.c2p(5 + (1-2*self.rho(5))*s_tracker.get_value(), s_tracker.get_value()))
        line = Line(heli.get_center(),heli.get_center()+10*DOWN, stroke_width=1)
        return VGroup(line,heli)

    def get_plots(self, rho_init, c, u, t_tracker, tMax, dx = .2, dt = .01,
                  car_spacing = .2, road_y = -.5, extend_characteristics = False, timeline = False, 
                  use_mask=False, bottom_only=False, track_car=-1, resolve_intersections=True, char_gap=1): 
        t = 0 

        axes_rho = Axes(
            x_range=[0, 10, 1],
            y_range=[0, 1, .5],
            x_length=12,
            y_length= 6 if bottom_only else 2,
            axis_config={"color": WHITE},
            tips=False,
        ).to_edge(DOWN, buff=1)
        
        axes_char = Axes(
            x_range=[0, 10, 1],
            y_range=[0, tMax, 1],
            x_length=12,
            y_length=3,
            axis_config={"color": WHITE},
            tips=False,
        ).to_edge(UP)
        
        if use_mask:
            mask = Difference(
                Rectangle(height = config.frame_height, width = config.frame_width),
                Rectangle(height = config.frame_height*2, width = axes_char.x_length).shift(UP),
                stroke_opacity = 0,
                fill_color = config.background_color,
                fill_opacity = 1,
            )
        else:
            mask = Mobject()

        def linex(x, t):
            return x + t * c(rho_init(x))

        trackers = [Tracker(0,k*dx,c(rho_init(k*dx)), rho_init(k*dx), rho_init(k*dx), k) for k in range(-int(tMax/dx),int(10/dx)+int(tMax/dx))]
        old_trackers = []

        def shock(tr1, tr2, i):
            x = (tr1.x+tr2.x)/2
            new_rank = (tr1.rank+tr2.rank)/2
            #neighbour_left = i - 1
            #neighbour_right = i + 2
            if tr1.type == tr2.type == "c":
                v_shock = ((tr2.rho*u(tr2.rho))-(tr1.rho*u(tr1.rho)))/(tr2.rho-tr1.rho)
                return Tracker(t,x,v_shock,rho = tr1.rho, rho2 = tr2.rho,type="s",rank = new_rank )
            elif tr1.type == "c":
                v_shock = (tr2.rho2*u(tr2.rho2) - tr1.rho2*u(tr1.rho2)) / (tr2.rho2 - tr1.rho2)
                return Tracker(t,x,v_shock,rho = tr1.rho,rho2 = tr2.rho2,rank = new_rank , type = 's')
            elif tr2.type == "c":
                v_shock = (tr2.rho*u(tr2.rho) - tr1.rho*u(tr1.rho)) / (tr2.rho - tr1.rho)
                return Tracker(t,x,v_shock,rho = tr1.rho, rho2=tr2.rho,rank = new_rank , type = 's')
            else:    
                v_shock = (tr2.rho2*u(tr2.rho2) - tr1.rho*u(tr1.rho)) / (tr2.rho2 - tr1.rho)
                return Tracker(t,x,v_shock,rho = tr1.rho, rho2 = tr2.rho2,rank = new_rank , type = 's')

        # Initialise cars
        cars_init = [-tMax]
        while cars_init[-1] < 12:
            spacing = lambda x: car_spacing/rho_init(x)
            cars_init += [ cars_init[-1] + spacing(cars_init[-1]) ]
        cars = [Tracker(0,x,1-rho_init(x), rho_init(x), rho_init(x), x, type="car") for x in cars_init]

        # Time-evolution of all trackers
        for k in range(int(tMax/dt)+1):
            # Increment time
            t += dt
            for tr in trackers:
                tr.increment(dt)
                
            # Check for crossing trackers
            i = 0
            while i < len(trackers)-2 and resolve_intersections:
                if trackers[i].x > trackers[i+1].x:
                    old_trackers += trackers[i:i+2]
                    trackers = trackers[:i] + [shock(trackers[i],trackers[i+1], i)] + trackers[i+2:]
                i += 1
            
            # Check for big gaps
            if resolve_intersections:
                for j in range(len(trackers)-2):
                    tr1 = trackers[j+1]
                    tr2 = trackers[j]
                    tol = 1.2
                    if extend_characteristics == False:
                        if (trackers[j+1].x - trackers[j].x) > tol*dx:
                            new_tracker = Tracker(t, ((tr1.x + tr2.x)/2), c((tr1.rho + tr2.rho)/2), (tr1.rho + tr2.rho)/2, (tr1.rho + tr2.rho)/2,rank = (tr1.rank+tr2.rank)/2, type='c')
                            trackers = trackers[:j+1] + [new_tracker] + trackers[j+1:]
                    else:
                        if (trackers[j+1].x - trackers[j].x) > tol*dx:
                            x_change = t*(c((tr1.rho + tr2.rho)/2))
                            new_tracker = Tracker(0, ((tr1.x + tr2.x)/2)-x_change, c((tr1.rho + tr2.rho)/2), (tr1.rho + tr2.rho)/2, (tr1.rho + tr2.rho)/2,rank = (tr1.rank+tr2.rank)/2, type='c')
                            for l in range(int(t/dt)):
                                new_tracker.increment(dt)
                            trackers = trackers[:j+1] + [new_tracker] + trackers[j+1:]
            
            # Check for vanishing shocks
            j = 0
            while j < len(trackers)-2:
                j += 1
                if trackers[j].type == "s" and trackers[j+1].rho - trackers[j-1].rho < .05:
                    old_trackers += [trackers[j]]
                    trackers = trackers[:j] + trackers[j+1:]
                        
            # Move cars along
            for car in cars:
                car.increment(dt) 
            for i in range(len(cars)-1):
                true_speed = 1 - car_spacing/(cars[i+1].x - cars[i].x)
                cars[i].c = .7*true_speed + .3*rate_functions.ease_in_sine(true_speed) # hack to slow down queue a little

        # place car graphics
        wheel = VGroup(Circle(fill_opacity=1).set_color(BLACK),Circle(fill_opacity=1,stroke_width=0).set_color(GRAY).scale(.6)).scale(.25).shift(.05*UP)
        body = Polygon([-.4,0,0],[1.4,0,0],[1.3,.4,0],[1,.5,0],[.7,.9,0],[-.2,.9,0],[-.4,.4,0],fill_opacity=1,stroke_width=0).set_color(WHITE)
        windows = VGroup(
            Polygon([-.2,.5,0],[.2,.5,0],[.2,.8,0],[-.1,.8,0],fill_opacity=1,stroke_width=0).set_color(config.background_color),
            Polygon([.8,.5,0],[.35,.5,0],[.35,.8,0],[.6,.8,0],fill_opacity=1,stroke_width=0).set_color(config.background_color)
        )
        car_image = VGroup(body,wheel,wheel.copy().shift(RIGHT),windows).scale(.2)
        
        def get_cars():
            out = []
            for car in cars:
                if not(car.interpolate(t_tracker.get_value()) == None):
                    newcar = car_image.copy()
                    if len(out) == track_car:
                        newcar[0].set_color(RED)
                    out += [newcar.move_to(axes_char.c2p( car.interpolate(t_tracker.get_value()), 0 )).shift(road_y*UP)]
            if timeline:
                return VGroup(*out,Line(axes_char.c2p(0,t_tracker.get_value()),axes_char.c2p(10,t_tracker.get_value())))
            else:
                return VGroup(*out)

        road = always_redraw(get_cars)
                          
        #place characteristics
        all_trackers = old_trackers+trackers
        tracker_plots = []
        
        for tr in all_trackers:
            i +=1
            if tr.type == "c" and i%char_gap == 0:
                kw_args = {"add_vertex_dots":False, "line_color": RED, "stroke_opacity": .7, "stroke_width": 3}
                tracker_plots += [axes_char.plot_line_graph(tr.xhistory,tr.thistory,**kw_args) ]
        for tr in all_trackers:
            if tr.type == "s":
                kw_args = {"add_vertex_dots":False, "line_color": BLUE}
                tracker_plots += [axes_char.plot_line_graph(tr.xhistory,tr.thistory,**kw_args) ]
        tracker_plots = VGroup(*tracker_plots)
                               
        s_curve = always_redraw(
            lambda: axes_rho.plot_line_graph(
                x_values = [linex(k*dx, t_tracker.get_value()) for k in range(-int(tMax/dx),int(10/dx)+int(tMax/dx))],
                y_values = [rho_init(k*dx) for k in range(-int(tMax/dx),int(10/dx)+int(tMax/dx))],
                add_vertex_dots=False,
                line_color=BLUE,
                stroke_width=1
            )
        )
        
        all_trackers = sorted(all_trackers, key = lambda x: x.rank)

        def get_rho_graph():
            x_values = []
            y_values = []

            for k in range(len(all_trackers)):
                x = all_trackers[k].interpolate(t_tracker.get_value())
                if x != None:
                    x_values += [x]
                    y_values += [all_trackers[k].rho]
                    if k+1 < len(all_trackers):
                        if all_trackers[k].type=="s":
                            i = k+1
                            x2 = all_trackers[i].interpolate(t_tracker.get_value())
                            while x2 == None or x2 < x and i+1 < len(all_trackers): 
                                i+=1 # Find the active neighbour
                                x2 = all_trackers[i].interpolate(t_tracker.get_value())
                            interpolation_factor = min((x2-x)/(1.2*dx),1)
                            x_values += [x]
                            y_values += [interpolation_factor*all_trackers[k].rho2 + (1-interpolation_factor)*all_trackers[i].rho ]
                else:
                    pass
            if len(x_values) > 0:
                return axes_rho.plot_line_graph(x_values, y_values, add_vertex_dots=False, line_color = BLUE)
            else:
                return Mobject()

        truncated_curve = always_redraw(get_rho_graph)
        
        moving_mask = always_redraw(lambda: Rectangle(
            width = axes_char.x_length, 
            height = 10,
            fill_opacity = 1,
            stroke_width = 0,
            fill_color = config.background_color
        ).align_to(axes_char.c2p(0.1,0),DOWN).shift([0, ((t_tracker.get_value()-.1)*3)/tMax,0]))

        axes_rho_labels = axes_rho.get_axis_labels(y_label="\\rho",x_label="x")
        axes_char_labels = axes_char.get_axis_labels(y_label="t",x_label="x")
        rho_graph = axes_rho.plot(lambda x: rho_init(x), color=BLUE, stroke_width=1, use_smoothing=False)
        tracker_plots.to_edge(UP)

        self.add_foreground_mobject(mask)
        top_plot = VGroup(axes_char, axes_char_labels, tracker_plots, moving_mask)
        bottom_plot = VGroup(axes_rho, axes_rho_labels, rho_graph, s_curve, truncated_curve)

        return(road, bottom_plot, top_plot) 
