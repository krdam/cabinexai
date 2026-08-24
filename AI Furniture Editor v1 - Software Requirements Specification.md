# AI Furniture Editor v1
## Software Requirements Specification for Development

**Version:** 1.0  
**Product type:** Local-first furniture design and manufacturing preparation application  
**Primary scope:** Furniture modeling, LLM integration, manual GUI editing, validation, nesting and manufacturing documentation.

---

# 1. Product Goal

AI Furniture Editor v1 shall allow a user to create and modify custom furniture using two interaction channels:

1. an external LLM connected through MCP;
2. a visual furniture editor.

Both interaction channels must operate on the same underlying `Project Model`.

The system shall allow the user to:

- create furniture through an LLM;
- inspect the generated furniture in 3D;
- manually modify parts;
- change dimensions, position and materials;
- inspect machining operations;
- define edge banding;
- validate the design;
- generate a cut list;
- calculate sheet nesting;
- generate manufacturing drawings;
- export a Manufacturing Package.

Direct CNC machine export is outside v1 scope.

Source requirements define `Project Model` as the single source of truth shared between GUI, MCP, validation and manufacturing components. fileciteturn0file0L51-L82

---

# 2. Core Architecture

## 2.1 Single Source of Truth

The system SHALL maintain one canonical project representation:

```text
Project Model
```

The following components SHALL read or modify this model:

```text
GUI Editor
MCP Server
Furniture Core
Validation Engine
Manufacturing Engine
Nesting Engine
Export Engine
```

Neither GUI nor LLM SHALL maintain an independent authoritative representation of furniture geometry.

---

# 3. Logical Architecture

```text
External LLM
     |
     | MCP
     v
+-------------------+
|    MCP Server     |
+---------+---------+
          |
          v
+-------------------+
|  Furniture Core   |
|                   |
|   Project Model   |
+----+----------+---+
     |          |
     |          |
     v          v
 Validation   Manufacturing
 Engine       Engine
                 |
          +------+------+
          |             |
       Nesting        Drawings
          |             |
          +------+------+
                 |
              Export

GUI
 |
 | REST / WebSocket
 v
Furniture Core
```

---

# 4. Deployment Architecture

v1 SHALL be local-first.

Initial development architecture:

```text
Browser
   |
React GUI
   |
FastAPI
   |
Furniture Core
   |
Local Storage
```

Recommended local services:

```text
GUI: localhost:3000
API: localhost:8000
MCP: local MCP server
```

The requirements explicitly allow later desktop packaging through Tauri while keeping the first technical prototype browser-based. fileciteturn0file0L1190-L1227

---

# 5. Technology Constraints

## 5.1 Frontend

Recommended stack:

```text
React
TypeScript
Three.js
React Three Fiber
```

State management:

```text
Zustand
or
Redux Toolkit
```

The exact state management library is not mandatory.

## 5.2 Backend

Recommended stack:

```text
Python
FastAPI
Pydantic
```

These technologies are proposed by the source specification rather than being product-level behavioral requirements. fileciteturn0file0L1117-L1141

---

# 6. Core Domain Model

Minimum domain entities:

```text
Project
Assembly
Part
Material
EdgeBand
Hardware
Operation
Constraint
ManufacturingProfile
```

---

# 7. Project Model

A Project SHALL contain at minimum:

```text
id
name
assemblies
parts
materials
hardware
constraints
manufacturing_profile
metadata
history
```

The exact serialization format may evolve, but compatibility and migrations SHOULD be supported once real projects are created.

---

# 8. Part Entity

Every furniture part SHALL support:

```text
id
name
semantic_role
geometry
transform
material
grain
edges
operations
constraints
visibility
locked
```

This entity SHALL be generic enough to represent arbitrary furniture parts.

The system SHALL NOT restrict LLM creation to predefined product types such as:

```text
Cabinet
Kitchen
Wardrobe
Table
```

Templates MAY exist as creation accelerators.

The source requirement explicitly requires generic part-based furniture construction rather than a template-only model. fileciteturn0file0L1005-L1039

---

# 9. Coordinate System

The system SHALL define a documented global coordinate system.

Each Part SHALL additionally have its own manufacturing coordinate system.

Manufacturing coordinates SHALL NOT depend on the current location of the part within the assembly.

Each production drawing SHALL identify:

```text
Origin
X direction
Y direction
Face A
Face B
Orientation
```

This separation is required for stable manufacturing output. fileciteturn0file0L868-L881

---

# 10. Part Geometry

v1 SHALL support parametric panel-like parts.

Minimum dimensions:

```text
Length
Width
Thickness
```

Each part SHALL also contain transform properties:

```text
Position X
Position Y
Position Z

Rotation X
Rotation Y
Rotation Z
```

Geometry changes SHALL modify exact numeric Project Model values.

---

# 11. Material Entity

Material SHALL support at minimum:

```text
id
name
manufacturer
code
type
thickness
sheet_width
sheet_height
grain_direction
texture
color
available_edge_bands
```

Source material fields are defined directly in the GUI specification. fileciteturn0file0L169-L205

---

# 12. Material Library

The application SHALL maintain a local materials library.

Users SHALL be able to:

```text
search materials
filter materials
create custom material
edit custom material
delete custom material
assign material to part
change material texture
change material color
change grain direction
configure sheet dimensions
configure thickness
configure manufacturer
configure material code
configure available edge bands
```

Material changes SHALL propagate to:

```text
3D Viewer
Part Properties
Material Summary
Cut List
Nesting
Manufacturing Package
```

---

# 13. Edge Banding

Edge banding SHALL be stored per Part edge.

The model SHALL NOT store edge banding only as a part-level property.

Minimum logical edges:

```text
Top
Bottom
Left
Right
```

Each edge SHALL support:

```text
none
edge_band_material_id
thickness
```

Modification SHALL immediately affect manufacturing data.

---

# 14. Machining Operations

Supported v1 operations:

```text
HOLE
EDGE_HOLE
GROOVE
RABBET
CUTOUT
MILL
```

Each operation SHALL:

- belong to a Part;
- have a stable ID;
- contain numeric parameters;
- identify machining face where applicable;
- be selectable through GUI;
- be visible through MCP;
- be validated against Part geometry.

The GUI SHALL support:

```text
view operation
select operation
inspect parameters
edit numeric parameters where supported
delete operation
toggle operation visualization
```

A complex graphical CAD machining editor is NOT required in v1.

---

# 15. Assumption Provenance

Important generated or inferred values SHALL support provenance metadata.

Allowed values:

```text
USER_SPECIFIED
OBSERVED
CALCULATED
DEFAULT
ASSUMED
```

Critical assumptions SHOULD be displayed in Project Summary.

The source specification requires provenance storage even if the first GUI exposes only critical assumptions. fileciteturn0file0L1061-L1075

---

# 16. GUI Main Layout

The main editing interface SHALL contain:

```text
Top Toolbar
Project Tree
3D Viewport
Properties Panel
Status / Validation Area
```

Top-level commands SHALL include at minimum:

```text
Project
Save
Undo
Redo
View
Production
Export
```

---

# 17. Application Modes

The GUI SHALL provide four functional contexts:

```text
Design
Inspect
Materials
Production
```

These MAY be implemented as tabs, modes, workspaces or routes.

---

# 18. Design Mode

Design Mode SHALL support:

```text
3D viewing
object selection
move
resize
material change
color change
texture change
grain direction change
duplicate part
hide part
lock part
add simple part
delete part
basic alignment
assembly structure navigation
```

---

# 19. Inspect Mode

Inspect Mode SHALL support:

```text
dimensions
part selection
isolate selected
hide other parts
transparent mode
exploded view
front view
back view
left view
right view
top view
isometric view
machining visualization
hole visualization
groove visualization
rabbet visualization
edge band visualization
Face A / Face B visualization
operation coordinates
distance measurement
```

---

# 20. Materials Mode

Materials Mode SHALL provide:

```text
material list
search
filter
material editor
material creation
material assignment
edge band compatibility
texture settings
sheet properties
```

---

# 21. Production Mode

Production Mode SHALL provide:

```text
Validate Project
Preview Cut List
Preview Materials
Preview Nesting
Preview Part Drawings
Generate Manufacturing Package
```

---

# 22. 3D Viewer Requirements

The viewer SHALL support:

```text
orbit
pan
zoom
fit model
fit selected
perspective camera
orthographic camera
front
rear
left
right
top
bottom
isometric
reset view
```

Additional visualization:

```text
grid
axes
bounding box
dimensions
selected highlight
hardware visibility
edge band visualization
machining visualization
```

The rendered geometry SHALL always reflect current Project Model state and SHALL NOT be a decorative approximation. fileciteturn0file0L237-L271

---

# 23. Object Selection

Selection SHALL remain synchronized between:

```text
Project Tree
3D Viewer
Properties Panel
Validation Panel
Operation List
```

Selecting an entity in any supported location SHOULD make the same entity active everywhere else.

---

# 24. Project Tree

Project Tree SHALL display assembly hierarchy.

Example:

```text
Project
└── Assembly
    ├── P01 Left Side
    ├── P02 Right Side
    ├── P03 Bottom
    ├── P04 Top
    ├── P05 Partition
    ├── P06 Shelf
    └── Hardware
```

Required operations:

```text
select
multi-select
hide/show
lock/unlock
rename
duplicate
delete
isolate
filter by type
filter machined parts
filter by material
```

---

# 25. Properties Panel

Part properties SHALL include:

## Identity

```text
ID
Name
Semantic Role
```

## Position

```text
X
Y
Z
Rotation X
Rotation Y
Rotation Z
```

## Size

```text
Length
Width
Thickness
```

## Material

```text
Material
Thickness
Texture
Color
Grain Direction
```

## Edge Banding

Edge properties for each relevant edge.

## Operations

List of machining operations.

---

# 26. Manual Editing

The application SHALL support two editing methods.

## 26.1 Numeric Editing

The user SHALL be able to enter exact parameter values.

Example:

```text
Position X = 721 mm
Length = 560 mm
Material = EGGER W1000 ST9
```

## 26.2 3D Manipulator

Minimum required manipulation:

```text
Move
Resize
```

Every graphical manipulation SHALL resolve to exact numeric model values.

The final numeric value SHALL be visible in GUI.

---

# 27. Dimensions

The system SHALL provide:

## Global Dimensions

```text
Width
Height
Depth
```

## Selected Part Dimensions

```text
Length
Width
Thickness
```

## Manual Measurement

The user SHALL be able to select:

```text
two points
two edges
two surfaces
```

and obtain distance.

## Drawing Dimensions

Orthographic views SHALL support dimensional annotations.

---

# 28. Orthographic Views

Required views:

```text
Front
Back
Left
Right
Top
Bottom
```

The viewer SHALL provide:

```text
Fit View
Perspective / Orthographic
```

Dimensions displayed in orthographic mode SHALL not contain perspective distortion.

---

# 29. LLM Integration

The LLM SHALL interact with the application through MCP.

MCP SHALL manipulate domain objects and Project Model.

MCP SHALL NOT:

```text
control DOM
click GUI elements
modify GUI state as a substitute for domain modification
```

LLM operations SHALL result in the same Project Model mutations as GUI operations.

---

# 30. Minimum MCP Domains

MCP SHALL expose operations for:

```text
project
assemblies
parts
materials
operations
validation
manufacturing preview
```

Visualization state MAY be exposed where useful.

---

# 31. Materials MCP API

Minimum operations:

```text
materials.search
materials.get
materials.list
materials.create
materials.update
```

LLM and GUI SHALL use the same material library.

---

# 32. Recommended Part MCP Operations

The exact naming MAY differ, but equivalent functionality SHALL exist for:

```text
parts.list
parts.get
parts.create
parts.update
parts.delete
parts.duplicate

parts.set_transform
parts.set_dimensions
parts.set_material
parts.set_edge_band
```

These names are implementation-oriented API suggestions derived from the required GUI and MCP capabilities, not literal operation names defined by the source document.

---

# 33. Operation MCP Functions

Equivalent capabilities SHALL exist for:

```text
operations.list
operations.get
operations.create
operations.update
operations.delete
```

---

# 34. Project Synchronization

LLM flow:

```text
LLM
  ↓
MCP
  ↓
Project Model
  ↓
project.updated
  ↓
GUI
```

GUI flow:

```text
GUI
  ↓
API
  ↓
Project Model
  ↓
project.updated
  ↓
MCP-visible state
```

The GUI SHALL NOT require manual refresh after LLM changes.

Event-based synchronization using WebSocket or an equivalent mechanism is recommended by the source specification. fileciteturn0file0L526-L550

---

# 35. Update Event

The backend SHOULD publish structured events.

Example:

```json
{
  "event": "project.updated",
  "project_id": "project-001",
  "revision": 42,
  "source": "LLM",
  "changed_entities": [
    "part:P012"
  ]
}
```

The precise schema SHALL be defined during API design.

---

# 36. Concurrency and Revision Control

Every Project Model update SHOULD have a monotonically increasing revision identifier.

This allows the frontend and MCP clients to determine whether their state is current.

v1 does not require multi-user collaboration.

---

# 37. History

The application SHALL provide:

```text
Undo
Redo
History
```

Each significant mutation SHALL create a History entry.

History entry SHALL include:

```text
timestamp
source
entity
operation
old value
new value
```

Mutation source SHOULD identify at least:

```text
USER
LLM
SYSTEM
```

Example expected behavior is explicitly described in the source specification. fileciteturn0file0L554-L575

---

# 38. Undo / Redo

Significant user and LLM changes SHALL be reversible.

Undo SHALL restore Project Model state rather than only visual frontend state.

Redo SHALL replay the reverted model mutation.

---

# 39. Persistence

Projects SHALL be stored locally.

Minimum project representation:

```text
/project-name/
    project.json
```

Additional local storage:

```text
SQLite
local textures
generated files
```

SQLite SHALL store reusable libraries/settings such as:

```text
materials
edge bands
hardware library
settings
```

Project-specific furniture model SHALL be serializable as JSON. fileciteturn0file0L1146-L1167

---

# 40. Project File Operations

GUI SHALL support:

```text
New/Open as applicable
Save
Save As
Auto Save
Recent Projects
```

Unsaved changes SHALL be visibly indicated.

Opening a previously saved project SHALL reconstruct the same project without data loss.

---

# 41. Validation Engine

Validation SHALL execute before Production Export.

Minimum checks:

```text
missing dimensions
missing material
unknown thickness
operation outside part
hole outside part
invalid hole depth
operation conflicts
unresolved constraints
part intersections
unresolved entities
invalid edge banding
missing nesting-critical data
```

Severity:

```text
INFO
WARNING
ERROR
```

ERROR SHALL block final export unless an explicit supported override mode is used. fileciteturn0file0L601-L628

---

# 42. Validation Result Model

Validation issue SHOULD contain:

```text
id
severity
code
message
entity_type
entity_id
property
details
```

Example:

```json
{
  "severity": "ERROR",
  "code": "HOLE_OUTSIDE_BOUNDARY",
  "entity_type": "PART",
  "entity_id": "P014",
  "message": "Hole Ø5 lies outside part boundary"
}
```

---

# 43. Validation UI

Validation panel SHALL show:

```text
number of errors
number of warnings
individual issues
affected entity
human-readable message
```

Clicking a validation error SHALL:

```text
select affected object
show object in 3D
fit or zoom to object
open related property or operation
```

Source GUI behavior is explicitly defined here. fileciteturn0file0L632-L657

---

# 44. Production Preview

Before export, the user SHALL be able to preview:

```text
Project Summary
Cut List
Materials
Nesting
Part Drawings
```

Project Summary SHALL contain at minimum:

```text
overall dimensions
materials
part count
sheet count
machined part count
```

---

# 45. Cut List

Cut List SHALL contain all manufacturing parts.

Required fields:

```text
Part ID
Name
Quantity
Length
Width
Thickness
Material
Grain Direction
Edge Banding
```

---

# 46. Nesting Engine

The Nesting Engine SHALL optimize part placement on material sheets.

Input parameters SHALL include:

```text
sheet width
sheet height
part width
part height
quantity
material
thickness
grain direction
rotation allowed
kerf
sheet margin
```

Nesting SHALL be calculated independently for every:

```text
material + thickness
```

combination.

This behavior is explicitly defined in the source document. fileciteturn0file0L691-L719

---

# 47. Nesting Output

Nesting result SHALL provide:

```text
sheet number
sheet size
part placement
part IDs
remaining material
utilization
```

---

# 48. Nesting Settings

The user SHALL be able to configure:

```text
Kerf
Sheet margin
Minimum reusable offcut
Allow rotation
Respect grain direction
```

If not explicitly configured, values SHALL be inherited from `Production Profile`.

---

# 49. Production Profile

v1 SHALL support at least one Production Profile.

Minimum settings:

```text
default kerf
sheet margin
default visible edge
default hidden edge
default construction assumptions
```

Multiple profiles are not required for v1.

---

# 50. Manufacturing Package

Primary v1 export:

```text
PDF
```

Optional exports:

```text
XLSX
CSV
JSON
```

Not included:

```text
CNC
G-code
machine postprocessors
```

---

# 51. Manufacturing PDF Structure

PDF SHALL support the following logical sections.

## Section 1: Cover

```text
Project Name
Date
Preview Image
Overall Dimensions
Main Materials
```

## Section 2: General Views

```text
Isometric
Front
Top
Side
Overall Dimensions
```

## Section 3: Materials

```text
Sheet Materials
Thicknesses
Edge Bands
Total Requirements
```

## Section 4: Cut List

Complete part list.

## Section 5: Nesting

Layout per sheet/material/thickness.

## Section 6: Part Drawings

Supported modes:

```text
All Parts
Machined Parts Only
Selected Parts
```

Default:

```text
Machined Parts Only
```

These sections and defaults are explicitly prescribed by the GUI specification. fileciteturn0file0L739-L818

---

# 52. Part Drawing

For a machined Part, drawing SHALL contain:

## Header

```text
Part ID
Part Name
Material
Thickness
Blank Size
Quantity
Grain
```

## Edge Banding

Edge band data.

## Face A

2D manufacturing view.

## Face B

When relevant.

## Edge Operations

When relevant.

## Operations Table

For example:

```text
Type
Face
X
Y
Diameter / Width
Depth
```

Groove-like operations SHALL provide suitable parameters such as:

```text
Offset
Length
Width
Depth
```

---

# 53. Export Blocking

Manufacturing export SHALL NOT complete when blocking validation errors exist, except when explicitly supported override behavior is invoked.

Export failures SHALL not leave partially valid outputs presented as successful.

---

# 54. Application Status

GUI SHALL expose the following states:

```text
Loading
Saving
Saved
Unsaved
MCP Connected
MCP Disconnected
Validation Failed
Export Failed
```

When MCP is disconnected, local GUI editing SHALL continue to function. fileciteturn0file0L901-L935

---

# 55. Error Handling

User-facing errors SHALL be understandable without reading a stack trace.

Example:

```text
Unable to generate nesting.

Reason:
Material P18 has no sheet size.

Open material →
```

Technical diagnostics MAY be shown under expandable:

```text
Details
```

---

# 56. Update Pipeline

Every valid model mutation SHALL trigger the following logical process:

```text
1. Modify Project Model
2. Recalculate affected geometry
3. Update 3D representation
4. Update dependent dimensions
5. Update manufacturing data
6. Create History entry
```

This sequence is a direct source requirement. fileciteturn0file0L958-L967

---

# 57. Performance Requirements

The implementation SHOULD avoid unnecessary full-project rebuilds.

A change to one Part SHOULD update only affected:

```text
geometry
assembly calculations
validation
manufacturing dependencies
3D objects
```

when possible.

The source requirements do not specify numeric latency targets, so exact millisecond/SLA thresholds SHALL be established after prototype profiling rather than invented in this specification.

---

# 58. Reliability Requirements

The application SHALL prevent silent Project Model corruption.

Operations that fail validation at API/schema level SHALL:

```text
return an explicit error
leave previous valid state intact
not create a false successful History entry
```

---

# 59. Data Validation

All API and MCP commands that mutate geometry SHALL validate input types and ranges.

At minimum:

```text
dimensions must be numeric
dimensions must be valid for the Part type
material references must exist
operation coordinates must be numeric
entity IDs must exist for update/delete
```

Domain-level manufacturing validation remains the responsibility of Validation Engine.

---

# 60. Unit System

The GUI examples use millimeters.

The canonical unit system for v1 SHOULD therefore be millimeters unless the architecture specification later defines a conversion layer.

Internal calculations SHOULD use one canonical unit to prevent inconsistent manufacturing output.

This is an implementation inference based on all source examples using millimeters, rather than an explicit multi-unit product requirement.

---

# 61. Frontend State Responsibility

Frontend state SHALL contain UI state such as:

```text
selected objects
camera state
active mode
opened panels
temporary manipulator state
filters
```

Authoritative furniture data SHALL NOT exist only inside frontend state.

---

# 62. Backend Responsibility

Backend/Furniture Core SHALL own:

```text
Project Model
geometry parameters
materials assignment
operations
constraints
validation
history
project persistence
manufacturing data
```

---

# 63. 3D Rendering Responsibility

Three.js layer SHALL be considered a visualization of Project Model.

It SHALL NOT become the primary geometry database.

Changes performed using 3D manipulators SHALL first resolve into domain parameters, then rebuild affected rendered geometry.

---

# 64. LLM Input

Photos, sketches and reference images are passed to the LLM rather than processed directly by GUI.

Expected workflow:

```text
Image / Reference
       ↓
      LLM
       ↓
Construction interpretation
       ↓
MCP commands
       ↓
Project Model
       ↓
GUI
```

The GUI's responsibility is visual verification and manual correction rather than direct image understanding. fileciteturn0file0L1045-L1057

---

# 65. Out of Scope for v1

The following SHALL NOT be required for v1:

```text
Blender-like modeling
vertex editing
mesh modeling
complex sketch editor
full CAD constraint UI
manual CNC programming
toolpath editor
G-code preview
machine postprocessors
WoodWOP export
Biesse export
Homag export
automatic tooling
cutting speeds
cloud collaboration
multi-user editing
```

These exclusions are explicitly defined in the source scope. fileciteturn0file0L971-L983 fileciteturn0file0L1260-L1272

---

# 66. CNC Future Compatibility

Architecture SHALL allow a future pipeline:

```text
Project Model
    ↓
Part + Operations
    ↓
CNC Adapter
    ↓
Machine-specific Exporter
```

Adding the CNC layer SHOULD NOT require changing the fundamental Part entity or GUI project format. fileciteturn0file0L1276-L1290

---

# 67. Minimum API Groups

The REST/local API SHOULD be organized around:

```text
/projects
/assemblies
/parts
/materials
/operations
/validation
/manufacturing
/nesting
/history
/settings
```

Exact endpoint design remains an implementation decision.

---

# 68. Suggested Backend Modules

```text
app/
├── api/
├── domain/
│   ├── project/
│   ├── assembly/
│   ├── part/
│   ├── material/
│   ├── operations/
│   └── constraints/
├── geometry/
├── validation/
├── manufacturing/
├── nesting/
├── export/
├── persistence/
├── history/
├── events/
└── mcp/
```

This is a proposed implementation decomposition based on the required system responsibilities.

---

# 69. Suggested Frontend Modules

```text
src/
├── project/
├── viewer/
├── project-tree/
├── properties/
├── materials/
├── inspect/
├── production/
├── validation/
├── history/
├── api/
├── events/
└── state/
```

---

# 70. Development Workstreams

Recommended implementation decomposition:

## Workstream A: Furniture Core

```text
Project Model
Part model
Assembly model
Material model
Operations
Serialization
```

## Workstream B: API

```text
CRUD
project commands
validation commands
manufacturing commands
WebSocket events
```

## Workstream C: 3D Editor

```text
Three.js representation
selection
camera
views
manipulators
dimensions
machining visualization
```

## Workstream D: MCP

```text
MCP server
domain tools
Project Model integration
LLM-visible state
```

## Workstream E: Manufacturing

```text
Cut List
Materials Summary
Nesting
Part Drawings
PDF
```

## Workstream F: Persistence and History

```text
Save
Load
Autosave
Undo
Redo
History
```

---

# 71. Recommended Implementation Order

## Phase 1: Domain Core

Build:

```text
Project
Assembly
Part
Material
Project JSON
basic geometry
```

Acceptance:

A project can be created, saved and reopened without GUI.

## Phase 2: API

Build:

```text
Parts CRUD
Materials CRUD
Project load/save
events
```

Acceptance:

Project can be completely manipulated through API.

## Phase 3: 3D Viewer

Build:

```text
rendering
selection
camera controls
orthographic views
```

Acceptance:

API-created project appears correctly in GUI.

## Phase 4: Manual Editing

Build:

```text
Properties
move
resize
materials
edge banding
```

Acceptance:

GUI mutation persists to Project Model.

## Phase 5: MCP

Build:

```text
MCP Server
project tools
part tools
material tools
operation tools
```

Acceptance:

LLM change appears in GUI without refresh.

## Phase 6: Validation

Build validation engine and validation UI.

## Phase 7: Manufacturing

Build:

```text
Cut List
Materials Summary
Nesting
Part Drawings
```

## Phase 8: Export

Generate Manufacturing PDF.

## Phase 9: Hardening

```text
History
Undo/Redo
Autosave
error handling
migration strategy
performance optimization
```

---

# 72. Definition of Done

AI Furniture Editor v1 is considered functionally complete when a user can:

- [ ] Open a local project.
- [ ] Receive a furniture model created by an LLM through MCP.
- [ ] See LLM changes without manual refresh.
- [ ] Orbit, pan and zoom the model.
- [ ] Switch to orthographic views.
- [ ] Select any Part.
- [ ] View exact Part dimensions.
- [ ] Change Part position numerically.
- [ ] Change Part position using a 3D manipulator.
- [ ] Resize a Part.
- [ ] Assign another material.
- [ ] Change texture/decor.
- [ ] Change grain direction.
- [ ] Configure edge banding.
- [ ] View machining operations.
- [ ] Inspect machining parameters.
- [ ] Use Undo.
- [ ] Use Redo.
- [ ] View modification History.
- [ ] Save a project.
- [ ] Reopen the project without losing information.
- [ ] Run Validation.
- [ ] See validation errors.
- [ ] Navigate from an error to the affected Part.
- [ ] Generate Cut List.
- [ ] Generate material requirements.
- [ ] Generate optimized sheet nesting.
- [ ] Preview manufacturing drawings.
- [ ] Select All / Machined / Selected drawing modes.
- [ ] Generate Manufacturing PDF.

This is consistent with the source Definition of Done, which defines the complete v1 user workflow from opening a project through manufacturing PDF export and reopening the project without data loss. fileciteturn0file0L1294-L1318

---

# 73. Fundamental Engineering Rule

The implementation SHALL preserve the following ownership model:

```text
LLM
= understands user intent

GUI
= visualization + manual correction

Furniture Core
= authoritative engineering data

Manufacturing Engine
= production representation

Project Model
= single source of truth
```

Any architecture in which the LLM, GUI or renderer maintains an independent authoritative furniture model SHALL be considered incompatible with the product architecture. fileciteturn0file0L1322-L1334