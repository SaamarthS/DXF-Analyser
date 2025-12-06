import tkinter as tk
from tkinter import filedialog
import math

# Entity classes to represent geometric entities
class Entity:
    def __init__(self, layer):
        self.layer = layer

    def bbox(self):
        # Base method for bounding box, to be overridden
        raise NotImplementedError

    def area(self):
        # Base method for surface area, default 0 for non-closed shapes
        return 0.0

    def volume(self, thickness=0.0):
        # Base method for volume, assuming extrusion of area by thickness
        return self.area() * thickness

class Line(Entity):
    def __init__(self, start, end, layer):
        super().__init__(layer)
        self.start = start  # tuple (x, y)
        self.end = end      # tuple (x, y)

    def length(self):
        # Calculate the Euclidean distance between start and end points
        return math.dist(self.start, self.end)

    def bbox(self):
        # Return bounding box as (min_x, min_y, max_x, max_y)
        return (min(self.start[0], self.end[0]), min(self.start[1], self.end[1]),
                max(self.start[0], self.end[0]), max(self.start[1], self.end[1]))

class Circle(Entity):
    def __init__(self, center, radius, layer):
        super().__init__(layer)
        self.center = center  # tuple (x, y)
        self.radius = radius  # float

    def area(self):
        # Surface area for a circle (πr²)
        return math.pi * self.radius ** 2

    def bbox(self):
        # Bounding box for a circle
        x, y = self.center
        r = self.radius
        return (x - r, y - r, x + r, y + r)

class Arc(Entity):
    def __init__(self, center, radius, start_angle, end_angle, layer):
        super().__init__(layer)
        self.center = center          # tuple (x, y)
        self.radius = radius          # float
        self.start_angle = start_angle  # float in degrees
        self.end_angle = end_angle    # float in degrees

    def area(self):
        # Approximate surface area for arc sector (fraction of full circle)
        angle_rad = math.radians(abs(self.end_angle - self.start_angle))
        return (angle_rad / (2 * math.pi)) * math.pi * self.radius ** 2

    def bbox(self):
        # Approximate bounding box using the circle's bounding box (simplified)
        x, y = self.center
        r = self.radius
        return (x - r, y - r, x + r, y + r)

class LwPolyline(Entity):
    def __init__(self, vertices, layer, closed=False):
        super().__init__(layer)
        self.vertices = vertices  # list of tuples [(x1, y1), (x2, y2), ...]
        self.closed = closed      # bool indicating if the polyline is closed

    def length(self):
        # Sum the lengths of segments between consecutive vertices
        total = 0.0
        for i in range(len(self.vertices) - 1):
            total += math.dist(self.vertices[i], self.vertices[i + 1])
        if self.closed and len(self.vertices) > 1:
            total += math.dist(self.vertices[-1], self.vertices[0])
        return total

    def area(self):
        # Surface area using shoelace formula if closed
        if not self.closed or len(self.vertices) < 3:
            return 0.0
        total = 0.0
        for i in range(len(self.vertices)):
            j = (i + 1) % len(self.vertices)
            total += self.vertices[i][0] * self.vertices[j][1] - self.vertices[j][0] * self.vertices[i][1]
        return abs(total) / 2.0

    def bbox(self):
        # Bounding box based on all vertices
        if not self.vertices:
            return (0, 0, 0, 0)
        xs = [v[0] for v in self.vertices]
        ys = [v[1] for v in self.vertices]
        return (min(xs), min(ys), max(xs), max(ys))

# Function to parse a simplified DXF file and extract entities
def parse_dxf(filename):
    """
    Parses a DXF file to extract LINE, CIRCLE, ARC, and LWPOLYLINE entities.
    Returns a list of entity objects and a set of layers.
    """
    entities = []
    layers = set()
    with open(filename, 'r') as f:
        lines = [line.strip() for line in f if line.strip()]  # Read and strip all lines

    i = 0
    while i < len(lines):
        if lines[i] == '0' and i + 1 < len(lines) and lines[i + 1] == 'SECTION':
            i += 2
            if i < len(lines) and lines[i] == '2' and i + 1 < len(lines) and lines[i + 1] == 'ENTITIES':
                i += 2
                # Parse entities until ENDSEC
                while i < len(lines) and not (lines[i] == '0' and i + 1 < len(lines) and lines[i + 1] == 'ENDSEC'):
                    if lines[i] == '0':
                        entity_type = lines[i + 1]
                        i += 2
                        if entity_type == 'LINE':
                            layer = None
                            start = None
                            end = None
                            start_x = start_y = end_x = end_y = None
                            while i < len(lines) and lines[i] != '0':
                                code = int(lines[i])
                                value = lines[i + 1]
                                if code == 8:
                                    layer = value
                                elif code == 10:
                                    start_x = float(value)
                                elif code == 20:
                                    start_y = float(value)
                                elif code == 11:
                                    end_x = float(value)
                                elif code == 21:
                                    end_y = float(value)
                                i += 2
                            if layer and start_x is not None and start_y is not None and end_x is not None and end_y is not None:
                                start = (start_x, start_y)
                                end = (end_x, end_y)
                                entities.append(Line(start, end, layer))
                                layers.add(layer)
                        elif entity_type == 'CIRCLE':
                            layer = None
                            center = None
                            radius = None
                            center_x = center_y = None
                            while i < len(lines) and lines[i] != '0':
                                code = int(lines[i])
                                value = lines[i + 1]
                                if code == 8:
                                    layer = value
                                elif code == 10:
                                    center_x = float(value)
                                elif code == 20:
                                    center_y = float(value)
                                elif code == 40:
                                    radius = float(value)
                                i += 2
                            if layer and center_x is not None and center_y is not None and radius is not None:
                                center = (center_x, center_y)
                                entities.append(Circle(center, radius, layer))
                                layers.add(layer)
                        elif entity_type == 'ARC':
                            layer = None
                            center = None
                            radius = None
                            start_angle = end_angle = None
                            center_x = center_y = None
                            while i < len(lines) and lines[i] != '0':
                                code = int(lines[i])
                                value = lines[i + 1]
                                if code == 8:
                                    layer = value
                                elif code == 10:
                                    center_x = float(value)
                                elif code == 20:
                                    center_y = float(value)
                                elif code == 40:
                                    radius = float(value)
                                elif code == 50:
                                    start_angle = float(value)
                                elif code == 51:
                                    end_angle = float(value)
                                i += 2
                            if layer and center_x is not None and center_y is not None and radius is not None and start_angle is not None and end_angle is not None:
                                center = (center_x, center_y)
                                entities.append(Arc(center, radius, start_angle, end_angle, layer))
                                layers.add(layer)
                        elif entity_type == 'LWPOLYLINE':
                            layer = None
                            vertices = []
                            closed = False
                            num_vertices = 0
                            x = y = None
                            while i < len(lines) and lines[i] != '0':
                                code = int(lines[i])
                                value = lines[i + 1]
                                if code == 8:
                                    layer = value
                                elif code == 70:
                                    flags = int(value)
                                    closed = (flags & 1) != 0
                                elif code == 90:
                                    num_vertices = int(value)
                                elif code == 10:
                                    x = float(value)
                                elif code == 20:
                                    y = float(value)
                                    if x is not None:
                                        vertices.append((x, y))
                                        x = None
                                i += 2
                            if layer and vertices:
                                entities.append(LwPolyline(vertices, layer, closed))
                                layers.add(layer)
                        else:
                            # Skip unknown entities
                            while i < len(lines) and lines[i] != '0':
                                i += 2
                    else:
                        i += 1
            else:
                # Skip other sections
                while i < len(lines) and not (lines[i] == '0' and i + 1 < len(lines) and lines[i + 1] == 'ENDSEC'):
                    i += 1
                if i < len(lines):
                    i += 2
        else:
            i += 1
    return entities, layers

# Function to perform geometry analysis on the entities
def analyze(entities, thickness=0.0):
    """
    Analyzes the list of entities and computes required metrics, including surface area and volume.
    thickness: optional extrusion thickness for volume calculation.
    Returns a dictionary with analysis results.
    """
    num_entities = len(entities)
    num_lines = sum(1 for e in entities if isinstance(e, Line))
    num_circles = sum(1 for e in entities if isinstance(e, Circle))
    num_arcs = sum(1 for e in entities if isinstance(e, Arc))
    num_polylines = sum(1 for e in entities if isinstance(e, LwPolyline))
    total_length = sum(e.length() for e in entities if hasattr(e, 'length'))  # Sum lengths for Line and LwPolyline
    total_surface_area = sum(e.area() for e in entities)  # Sum areas for closed shapes
    total_volume = sum(e.volume(thickness) for e in entities)  # Sum volumes assuming extrusion

    # Compute bounding box
    if entities:
        bboxes = [e.bbox() for e in entities]
        min_x = min(b[0] for b in bboxes)
        min_y = min(b[1] for b in bboxes)
        max_x = max(b[2] for b in bboxes)
        max_y = max(b[3] for b in bboxes)
    else:
        min_x = min_y = max_x = max_y = 0.0

    # Layer information
    layer_counts = {}
    for e in entities:
        layer_counts[e.layer] = layer_counts.get(e.layer, 0) + 1
    layers_list = list(layer_counts.keys())

    return {
        'num_entities': num_entities,
        'num_lines': num_lines,
        'num_circles': num_circles,
        'num_arcs': num_arcs,
        'num_polylines': num_polylines,
        'total_length': total_length,
        'total_surface_area': total_surface_area,
        'total_volume': total_volume,
        'bbox': (min_x, min_y, max_x, max_y),
        'layers': layers_list,
        'layer_counts': layer_counts
    }

# Tkinter GUI setup
root = tk.Tk()
root.title("DXF Geometry Analyzer with Area and Volume")

# Thickness input
thickness_label = tk.Label(root, text="Extrusion Thickness for Volume:")
thickness_label.pack(pady=5)
thickness_entry = tk.Entry(root)
thickness_entry.insert(0, "0.0")  # Default thickness
thickness_entry.pack(pady=5)

# Button to load DXF file
def load_dxf():
    filename = filedialog.askopenfilename(filetypes=[("DXF files", "*.dxf")])
    if filename:
        try:
            thickness = float(thickness_entry.get())
            entities, layers = parse_dxf(filename)
            results = analyze(entities, thickness)
            # Clear and update the text area with results
            text.delete(1.0, tk.END)
            text.insert(tk.END, f"Number of entities: {results['num_entities']}\n")
            text.insert(tk.END, f"Total lines: {results['num_lines']}\n")
            text.insert(tk.END, f"Total circles: {results['num_circles']}\n")
            text.insert(tk.END, f"Total arcs: {results['num_arcs']}\n")
            text.insert(tk.END, f"Total polylines: {results['num_polylines']}\n")
            text.insert(tk.END, f"Total drawing length: {results['total_length']:.2f}\n")
            text.insert(tk.END, f"Total surface area: {results['total_surface_area']:.2f}\n")
            text.insert(tk.END, f"Total volume (extruded): {results['total_volume']:.2f}\n")
            text.insert(tk.END, f"Bounding Box: minX={results['bbox'][0]:.2f}, minY={results['bbox'][1]:.2f}, maxX={results['bbox'][2]:.2f}, maxY={results['bbox'][3]:.2f}\n")
            text.insert(tk.END, f"Layers present: {', '.join(results['layers'])}\n")
            text.insert(tk.END, "Entities per layer:\n")
            for layer, count in results['layer_counts'].items():
                text.insert(tk.END, f"  {layer}: {count}\n")

            # Draw preview on canvas
            canvas.delete("all")
            if entities:
                min_x, min_y, max_x, max_y = results['bbox']
                width = max_x - min_x if max_x != min_x else 1
                height = max_y - min_y if max_y != min_y else 1
                scale_x = 380 / width
                scale_y = 380 / height
                scale = min(scale_x, scale_y)
                offset_x = 10 - min_x * scale
                offset_y = 10 + max_y * scale  # Flip Y for canvas (top-left origin)
                for e in entities:
                    if isinstance(e, Line):
                        x1 = e.start[0] * scale + offset_x
                        y1 = offset_y - e.start[1] * scale
                        x2 = e.end[0] * scale + offset_x
                        y2 = offset_y - e.end[1] * scale
                        canvas.create_line(x1, y1, x2, y2, fill="black")
                    elif isinstance(e, Circle):
                        cx = e.center[0] * scale + offset_x
                        cy = offset_y - e.center[1] * scale
                        r = e.radius * scale
                        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline="black")
                    elif isinstance(e, Arc):
                        cx = e.center[0] * scale + offset_x
                        cy = offset_y - e.center[1] * scale
                        r = e.radius * scale
                        canvas.create_arc(cx - r, cy - r, cx + r, cy + r,
                                          start=e.start_angle, extent=e.end_angle - e.start_angle, outline="black")
                    elif isinstance(e, LwPolyline):
                        points = []
                        for v in e.vertices:
                            px = v[0] * scale + offset_x
                            py = offset_y - v[1] * scale
                            points.extend([px, py])
                        canvas.create_line(*points, fill="black")
        except Exception as e:
            text.delete(1.0, tk.END)
            text.insert(tk.END, f"Error parsing file: {str(e)}\n")

button = tk.Button(root, text="Load DXF", command=load_dxf)
button.pack(pady=10)

# Text area for displaying analysis results
text = tk.Text(root, height=15, width=60, wrap=tk.WORD)
text.pack(pady=10)

# Canvas for optional geometry preview
canvas = tk.Canvas(root, width=400, height=400, bg='white')
canvas.pack(pady=10)

# Start the Tkinter main loop
root.mainloop()
