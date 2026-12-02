import { DOT_INK, MEASURE_INK, MEASURE_PALETTE, OUTLINE_INK } from "./palette";
import { formatSquareMetres, getCentre, getDistance, getPathArea, getTotals, isClosable, MAXIMUM_POINTS, type LatLngLiteral, type MeasureShape, type MeasureTotals, type MeasureType } from "./shapes";

// The drawing on the map, the same in the portal and on the Address form in Desk. It holds no UI of its own:
// the screen around it shows the toolbar and reads `EditorState` from onChange.
// Points: Add point puts the next corner where the crosshair in the middle of the map is (QuoteIQ style: the customer moves the map,
// not a finger onto a dot), and on a mouse a click adds one too. The first point, Finish or Enter closes the shape. Undo or Backspace
// takes the last point off, Esc drops the shape being drawn. Tapping a shape's area label selects it, to drag its corners, retype or
// delete it. Shapes never catch a tap meant for a new point, because paving often sits inside the grass.
// The pin moves only after Move pin. With a mouse, the next click on the map is the new pin position. On touch the pin sits at the
// centre of the map, the crosshair is hidden, and the pin follows the centre until Done.
// While drawing, a dotted line runs from the last point to the cursor (mouse) or the crosshair (touch), and a second dotted line
// from there back to the first point once there are three points, so the next edge and the closing edge are both visible.

export type EditorState = {
  // The selected shape's type, else the type of the next shape
  type: MeasureType;
  shapes: { type: MeasureType; area: number }[];
  drawing: { type: MeasureType; points: number; area: number; isClosable: boolean } | null;
  selected: number | null;
  totals: MeasureTotals;
  hasPin: boolean;
  isPinMovable: boolean;
  // The crosshair is for touch screens, and is hidden while the pin is being placed
  isCrosshairShown: boolean;
};

// A shape shown for reference only (another Route Zone): faint, never clickable, with a text label
export type MapOutline = { path: LatLngLiteral[]; label: string };

// A point shown for reference only (a property or a waitlisted lead on the zone map): a small dot, never clickable
export type MapDot = { position: LatLngLiteral; kind: "property" | "waiting" };

export type EditorOptions = {
  centre: LatLngLiteral;
  shapes: MeasureShape[];
  outlines?: MapOutline[];
  dots?: MapDot[];
  pin?: LatLngLiteral | null;
  isReadOnly?: boolean;
  // A click on the map adds a point. Off on touch screens, where Add point does it, so moving the map never adds a point.
  isTapToAdd?: boolean;
  onChange?: (state: EditorState) => void;
  onPinMoved?: (pin: LatLngLiteral) => void;
};

type DrawnShape = { type: MeasureType; polygon: any; label: any };
type Drawing = { type: MeasureType; points: LatLngLiteral[]; line: any; guide: any; closingHint: any; preview: any; vertices: any[]; label: any };

export class MeasureEditor {
  private map: any;
  private pin: any = null;
  private shapes: DrawnShape[] = [];
  private drawing: Drawing | null = null;
  private selected: number | null = null;
  private drawType: MeasureType = "grass";
  private isPinMovable = false;
  private pointer: LatLngLiteral | null = null;
  private outlines: { polygon: any; label: any }[] = [];
  private dots: any[] = [];
  private Label: any;

  constructor(
    private maps: any,
    element: HTMLElement,
    private options: EditorOptions,
  ) {
    this.Label = createLabelClass(maps);
    // No Google controls at all (Street View, map type, zoom, camera): the screen around the map draws its own in the Evergro theme
    this.map = new maps.Map(element, { center: options.centre, zoom: 20, mapTypeId: "satellite", tilt: 0, disableDefaultUI: true, gestureHandling: "greedy", clickableIcons: false, keyboardShortcuts: false });
    if (options.pin) this.placePin(options.pin);
    options.outlines?.forEach((outline) => this.addOutline(outline));
    options.dots?.forEach((dot) => this.addDot(dot));
    options.shapes.forEach((shape) => this.addShape(shape.type, shape.path));
    if (!options.isReadOnly) this.map.addListener("click", (event: any) => this.tap(event.latLng.toJSON()));
    this.map.addListener("center_changed", () => this.followCentre());
    if (!options.isReadOnly && this.isTapToAdd) this.map.addListener("mousemove", (event: any) => this.followPointer(event.latLng.toJSON()));
    this.fitShapes();
    this.redraw();
  }

  private get isTapToAdd(): boolean {
    return this.options.isTapToAdd ?? true;
  }

  get isReadOnly(): boolean {
    return Boolean(this.options.isReadOnly);
  }

  getState(): EditorState {
    return {
      type: this.selected === null ? this.drawType : this.shapes[this.selected].type,
      shapes: this.shapes.map((shape) => ({ type: shape.type, area: getPathArea(getPath(shape.polygon)) })),
      drawing: this.drawing && { type: this.drawing.type, points: this.drawing.points.length, area: getPathArea(this.drawing.points), isClosable: isClosable(this.drawing.points) },
      selected: this.selected,
      totals: getTotals(this.getShapes()),
      hasPin: Boolean(this.pin),
      isPinMovable: this.isPinMovable,
      isCrosshairShown: !this.isTapToAdd && !this.isPinMovable,
    };
  }

  getShapes(): MeasureShape[] {
    return this.shapes.map((shape) => ({ type: shape.type, path: getPath(shape.polygon) }));
  }

  getPin(): LatLngLiteral | null {
    return this.pin?.getPosition()?.toJSON() ?? null;
  }

  getCentre(): LatLngLiteral {
    return this.map.getCenter().toJSON();
  }

  // With a shape selected, retypes that shape only. Otherwise sets the type of the shape being drawn and of the next ones.
  setType(type: MeasureType) {
    if (this.isReadOnly) return;
    if (this.selected !== null) this.shapes[this.selected].type = type;
    else {
      this.drawType = type;
      if (this.drawing) this.drawing.type = type;
    }
    this.redraw();
  }

  // Add point: the crosshair's spot becomes the next corner. Back on the first corner, it closes the shape.
  addCentrePoint() {
    const centre = this.getCentre();
    const first = this.drawing?.points[0];
    if (first && isClosable(this.drawing!.points) && getDistance(first, centre) <= this.getCloseDistance()) this.finish();
    else this.addPoint(centre);
  }

  zoomBy(step: number) {
    this.map.setZoom(this.map.getZoom() + step);
  }

  // Move pin. Mouse: the next click on the map is the new position. Touch: the pin sits at the centre of the map and follows
  // it until Done.
  setPinMovable(isMovable: boolean) {
    if (this.isReadOnly || isMovable === this.isPinMovable) return;
    this.isPinMovable = isMovable;
    if (isMovable && !this.isTapToAdd) this.placePin(this.getCentre());
    if (!isMovable && this.pin && !this.isTapToAdd) this.options.onPinMoved?.(this.getPin()!);
    this.updateGuides();
    this.emit();
  }

  addPoint(point: LatLngLiteral) {
    if (this.isReadOnly) return;
    this.select(null);
    this.drawing ??= this.startDrawing();
    if (this.drawing.points.length >= MAXIMUM_POINTS) return;
    this.drawing.points.push(point);
    this.redraw();
  }

  finish(): boolean {
    if (!this.drawing || !isClosable(this.drawing.points)) return false;
    const { type, points } = this.drawing;
    this.clearDrawing();
    this.addShape(type, points);
    this.redraw();
    return true;
  }

  undo() {
    if (!this.drawing) return;
    this.drawing.points.pop();
    if (!this.drawing.points.length) this.clearDrawing();
    this.redraw();
  }

  cancel() {
    if (this.drawing) this.clearDrawing();
    else this.select(null);
    this.emit();
  }

  deleteSelected() {
    if (this.selected === null) return;
    const [shape] = this.shapes.splice(this.selected, 1);
    shape.polygon.setMap(null);
    shape.label.setMap(null);
    this.selected = null;
    this.emit();
  }

  select(index: number | null) {
    if (this.isReadOnly || (index !== null && this.drawing)) return;
    this.selected = index;
    // Only the selected shape takes clicks, so its corner handles can be dragged; the others let a tap through to the map
    this.shapes.forEach((shape, position) => shape.polygon.setOptions({ editable: position === index, clickable: position === index }));
    this.redraw();
  }

  // Jumps to an address found by the search, close enough to draw, and puts the pin there when the property has none yet.
  // A pin already placed stays: moving it is deliberate (Move pin). A read-only map only moves.
  goTo(location: LatLngLiteral, viewport: any | null) {
    this.showPlace(location, viewport);
    if (!viewport || this.map.getZoom() < 19) this.map.setZoom(20);
    if (!this.isReadOnly && !this.pin) this.placePin(location, true);
  }

  // Shows a place found by the search at its own size, so a suburb fills the map (the zone map), but never closer than
  // `maximumZoom`: a single building found by name would otherwise fill the screen. Never touches the pin.
  showPlace(location: LatLngLiteral, viewport: any | null, maximumZoom = MAXIMUM_START_ZOOM) {
    if (viewport) {
      this.map.fitBounds(viewport);
      this.maps.event.addListenerOnce(this.map, "idle", () => this.map.getZoom() > maximumZoom && this.map.setZoom(maximumZoom));
    } else {
      this.map.setCenter(location);
      this.map.setZoom(maximumZoom);
    }
  }

  // Desktop keys. Returns true when the key was used, so the caller can stop the browser's own action.
  handleKey(event: KeyboardEvent): boolean {
    const target = event.target as HTMLElement | null;
    if (this.isReadOnly || target?.closest("input, textarea, select, [contenteditable]")) return false;
    if (event.key === "Escape") this.cancel();
    else if (event.key === "Backspace" && this.drawing) this.undo();
    else if (event.key === "Enter" && this.drawing) this.finish();
    else if (event.key === "Delete" || (event.key === "Backspace" && this.selected !== null)) this.deleteSelected();
    else return false;
    return true;
  }

  destroy() {
    this.clearDrawing();
    this.shapes.forEach((shape) => {
      shape.polygon.setMap(null);
      shape.label.setMap(null);
    });
    this.outlines.forEach((outline) => {
      outline.polygon.setMap(null);
      outline.label.setMap(null);
    });
    this.dots.forEach((dot) => dot.setMap(null));
    this.pin?.setMap(null);
    this.maps.event.clearInstanceListeners(this.map);
  }

  private tap(point: LatLngLiteral) {
    if (this.isPinMovable && this.isTapToAdd) {
      this.placePin(point, true);
      this.isPinMovable = false;
      this.updateGuides();
      this.emit();
    } else if (this.isTapToAdd) this.addPoint(point);
    else if (this.selected !== null) this.select(null);
  }

  private followCentre() {
    if (this.isPinMovable && !this.isTapToAdd) this.pin?.setPosition(this.getCentre());
    this.updateGuides();
  }

  private followPointer(point: LatLngLiteral) {
    this.pointer = point;
    this.updateGuides();
  }

  // Close enough to the first corner, in metres: about 28 screen pixels at the current zoom
  private getCloseDistance(): number {
    const metresPerPixel = (156543.03392 * Math.cos((this.getCentre().lat * Math.PI) / 180)) / 2 ** this.map.getZoom();
    return metresPerPixel * 28;
  }

  // Where the next corner would go: under the cursor with a mouse, at the crosshair on touch
  private getAim(): LatLngLiteral | null {
    return this.isTapToAdd ? this.pointer : this.getCentre();
  }

  // Dotted lines: last corner to the aim, and the aim back to the first corner once the shape could close
  private updateGuides() {
    const drawing = this.drawing;
    if (!drawing) return;
    const aim = this.isPinMovable ? null : this.getAim();
    const last = drawing.points[drawing.points.length - 1];
    drawing.guide.setOptions({ path: aim && last ? [last, aim] : [] });
    drawing.closingHint.setOptions({ path: aim && isClosable(drawing.points) ? [aim, drawing.points[0]] : [] });
  }

  private placePin(position: LatLngLiteral, isMove = false) {
    if (this.pin) this.pin.setPosition(position);
    else this.pin = new this.maps.Marker({ map: this.map, position, draggable: false, clickable: false, title: "The property", zIndex: 1000 });
    if (isMove) this.options.onPinMoved?.(position);
  }

  private addShape(type: MeasureType, path: LatLngLiteral[]) {
    // A polygon made with a plain list keeps its own path, which getPath() returns (an MVCArray passed in breaks Google's code)
    const polygon = new this.maps.Polygon({ map: this.map, paths: [path], editable: false, clickable: false, ...getShapeStyle(type) });
    const shape: DrawnShape = { type, polygon, label: null };
    // On a read-only map a label is not a button: there is nothing to select
    shape.label = new this.Label(this.map, this.isReadOnly ? null : () => this.select(this.selected === this.shapes.indexOf(shape) ? null : this.shapes.indexOf(shape)));
    this.shapes.push(shape);
    // Only a selected shape is clickable; a click on it is a tap on the map
    polygon.addListener("click", (event: any) => this.tap(event.latLng.toJSON()));
    ["insert_at", "remove_at", "set_at"].forEach((name) => polygon.getPath().addListener(name, () => this.redraw()));
  }

  private addOutline({ path, label }: MapOutline) {
    const polygon = new this.maps.Polygon({ map: this.map, paths: [path], clickable: false, zIndex: 0, strokeColor: OUTLINE_INK.stroke, strokeOpacity: OUTLINE_INK.strokeOpacity, strokeWeight: 1, fillColor: OUTLINE_INK.fill, fillOpacity: OUTLINE_INK.fillOpacity });
    const note = new this.Label(this.map, null);
    note.showNote(getCentre(path), label);
    this.outlines.push({ polygon, label: note });
  }

  private addDot({ position, kind }: MapDot) {
    const icon = { path: this.maps.SymbolPath.CIRCLE, scale: 6, fillColor: DOT_INK[kind], fillOpacity: 1, strokeColor: DOT_INK.ring, strokeWeight: 2 };
    this.dots.push(new this.maps.Marker({ map: this.map, position, icon, clickable: false, zIndex: 900 }));
  }

  private startDrawing(): Drawing {
    const style = getShapeStyle(this.drawType);
    return {
      type: this.drawType,
      points: [],
      line: new this.maps.Polyline({ map: this.map, path: [], clickable: false, strokeColor: style.strokeColor, strokeWeight: 3 }),
      guide: new this.maps.Polyline({ map: this.map, path: [], clickable: false, ...getDottedStyle(MEASURE_INK.vertex) }),
      closingHint: new this.maps.Polyline({ map: this.map, path: [], clickable: false, ...getDottedStyle(MEASURE_INK.highlight) }),
      preview: new this.maps.Polygon({ map: this.map, paths: [[]], clickable: false, strokeOpacity: 0, fillColor: style.fillColor, fillOpacity: 0.25 }),
      vertices: [],
      label: new this.Label(this.map, null),
    };
  }

  private clearDrawing() {
    if (!this.drawing) return;
    this.drawing.line.setMap(null);
    this.drawing.guide.setMap(null);
    this.drawing.closingHint.setMap(null);
    this.drawing.preview.setMap(null);
    this.drawing.vertices.forEach((vertex) => vertex.setMap(null));
    this.drawing.label.setMap(null);
    this.drawing = null;
  }

  private redraw() {
    this.shapes.forEach((shape, index) => {
      const path = getPath(shape.polygon);
      shape.polygon.setOptions({ ...getShapeStyle(shape.type), strokeWeight: index === this.selected ? 4 : 2 });
      shape.label.show(getCentre(path), formatSquareMetres(getPathArea(path)), shape.type, index === this.selected);
    });
    if (this.drawing) this.redrawDrawing(this.drawing);
    this.emit();
  }

  private redrawDrawing(drawing: Drawing) {
    const style = getShapeStyle(drawing.type);
    drawing.line.setOptions({ path: drawing.points, strokeColor: style.strokeColor });
    drawing.preview.setOptions({ paths: [drawing.points], fillColor: style.fillColor });
    this.updateGuides();
    drawing.vertices.forEach((vertex) => vertex.setMap(null));
    drawing.vertices = drawing.points.map((point, index) => this.makeVertex(point, index === 0 && isClosable(drawing.points), drawing.type));
    if (isClosable(drawing.points)) drawing.label.show(getCentre(drawing.points), formatSquareMetres(getPathArea(drawing.points)), drawing.type);
    else drawing.label.hide();
  }

  // The first point grows and turns yellow once the shape can close, so it reads as "tap here to finish"
  private makeVertex(point: LatLngLiteral, isCloser: boolean, type: MeasureType) {
    const vertex = new this.maps.Marker({
      map: this.map,
      position: point,
      zIndex: isCloser ? 999 : 998,
      title: isCloser ? "Close the shape" : undefined,
      icon: { path: this.maps.SymbolPath.CIRCLE, scale: isCloser ? 11 : 6, fillColor: isCloser ? MEASURE_INK.highlight : MEASURE_INK.vertex, fillOpacity: 1, strokeColor: MEASURE_PALETTE[type].fill, strokeWeight: 3 },
    });
    vertex.addListener("click", () => (isCloser ? this.finish() : undefined));
    return vertex;
  }

  private fitShapes() {
    const points = this.shapes.flatMap((shape) => getPath(shape.polygon));
    if (points.length < MINIMUM_FIT) return;
    const bounds = new this.maps.LatLngBounds();
    points.forEach((point) => bounds.extend(point));
    this.map.fitBounds(bounds, 48);
    // A small lawn would zoom past the deepest satellite photos, which shows grey tiles
    this.maps.event.addListenerOnce(this.map, "idle", () => this.map.getZoom() > MAXIMUM_START_ZOOM && this.map.setZoom(MAXIMUM_START_ZOOM));
  }

  private emit() {
    this.options.onChange?.(this.getState());
  }
}

const MINIMUM_FIT = 3;
const MAXIMUM_START_ZOOM = 20;

const getPath = (polygon: any): LatLngLiteral[] =>
  polygon
    .getPath()
    .getArray()
    .map((point: any) => point.toJSON());

// A dotted line: Google draws it as a row of short dashes along an invisible stroke
const getDottedStyle = (color: string) => ({
  strokeOpacity: 0,
  icons: [{ icon: { path: "M 0,-1 0,1", strokeOpacity: 1, strokeColor: color, strokeWeight: 3, scale: 1 }, offset: "0", repeat: "10px" }],
});

const getShapeStyle = (type: MeasureType) => ({ fillColor: MEASURE_PALETTE[type].fill, fillOpacity: 0.45, strokeColor: MEASURE_PALETTE[type].stroke, strokeWeight: 2 });

// A small area label drawn on the map (Google's marker labels have no background, so they vanish on a satellite photo)
function createLabelClass(maps: any) {
  return class AreaLabel extends maps.OverlayView {
    element = document.createElement("div");
    position: LatLngLiteral | null = null;

    // A label with onSelect is a button: tapping it selects its shape. A label without one lets taps through.
    constructor(map: any, onSelect: (() => void) | null) {
      super();
      Object.assign(this.element.style, { position: "absolute", transform: "translate(-50%, -50%)", pointerEvents: onSelect ? "auto" : "none", cursor: onSelect ? "pointer" : "default", whiteSpace: "nowrap", padding: onSelect ? "7px 12px" : "3px 9px", borderRadius: "999px", background: "rgba(255,255,255,0.94)", color: MEASURE_INK.label, font: "700 12px/1.4 system-ui, sans-serif", boxShadow: "0 1px 4px rgba(0,0,0,0.35)", display: "none" });
      this.element.dataset.measureLabel = "";
      if (onSelect) {
        this.element.setAttribute("role", "button");
        this.element.addEventListener("click", (event) => {
          event.stopPropagation();
          onSelect();
        });
        maps.OverlayView.preventMapHitsAndGesturesFrom?.(this.element);
      }
      this.setMap(map);
    }

    onAdd() {
      (this as any).getPanes().floatPane.appendChild(this.element);
    }

    draw() {
      const point = this.position && (this as any).getProjection()?.fromLatLngToDivPixel(this.position);
      if (!point) return;
      this.element.style.left = `${point.x}px`;
      this.element.style.top = `${point.y}px`;
    }

    onRemove() {
      this.element.remove();
    }

    show(position: LatLngLiteral, text: string, type: MeasureType, isSelected = false) {
      this.position = position;
      this.element.textContent = text;
      this.element.style.borderLeft = `6px solid ${MEASURE_PALETTE[type].fill}`;
      this.element.style.outline = isSelected ? `3px solid ${MEASURE_INK.highlight}` : "none";
      this.element.style.display = "block";
      this.draw();
    }

    // A plain text label with no shape colour, for an outline
    showNote(position: LatLngLiteral, text: string) {
      this.position = position;
      this.element.textContent = text;
      this.element.style.opacity = "0.85";
      this.element.style.display = "block";
      this.draw();
    }

    hide() {
      this.element.style.display = "none";
    }
  };
}
