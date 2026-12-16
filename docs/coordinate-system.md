# Coordinate system

Depth should remain depth wherever a record is displayed. SeismoScope uses one spherical model for the globe and transect calculations, with explicit units and scale labels.

## The globe

Input positions use WGS84 longitude and latitude. Rendering uses an ideal sphere with Earth radius `R=6371 km`; it is not an ellipsoid, terrain, or geology model. Three.js uses an upward y-axis and world radius 1. East longitude is positive.

With latitude φ and longitude λ in radians:

`x=r cosφ cosλ; y=r sinφ; z=−r cosφ sinλ`

The inverse is `lon=atan2(−z,x); lat=asin(clamp(y/r))`.

| Reference point | Expected world position |
|---|---|
| Longitude 0°, latitude 0° | [1,0,0] |
| Longitude 90°E, latitude 0° | [0,0,−1] |
| North Pole | [0,1,0] |

A quarter of the equator is 10007.543398 km. Coastlines sit at radius 1.002 and epicentres at 1.005. Marker radius is `.003+.0008×clamp(M,0,9)`, or .003 when magnitude is unavailable. Symbol size does not represent physical diameter or energy.

## A line through the region

A transect is a chosen line from A to B, with a corridor on either side. It provides a local reference for comparing depths; it does not represent a fault.

Let δ be the haversine angular distance from A to the event, θe the initial bearing from A to the event, and θb the bearing from A to B:

- `cross=R asin(clamp(sinδ sin(θe−θb)))`
- `along=R atan2(sinδ cos(θe−θb),cosδ)`

Positive cross-track distance is to the right of A→B. For an eastward equatorial transect, a northern point has negative cross-track distance. At [longitude 5°, latitude 1°] relative to A[0,0]→B[10,0], along≈555.974633 km and cross≈−111.194927 km. Reversing A and B reverses the cross-track sign.

Endpoints must lie inside the study area. Length must be 50..3000 km and corridor half-width 25..500 km. Corridor boundaries are inclusive, with tolerance 1e−6 km.

## Showing depth

The 3D volume uses 100 km per world unit:

`x=along/100; y=−depth/100×exaggeration; z=cross/100`

Vertical factors 1, 2, and 5 are labeled. The transparent plane marks depth 0; it is not a geological layer.

In the SVG cross-section, depth increases downward. Negative depths appear above zero. Null depths are omitted and counted. The y-domain includes at least −10..100 km, with 10 km padding and rounding. Actual 2D vertical exaggeration is pixels per kilometre in y divided by pixels per kilometre in x; it is separate from the 3D control.

## Coastlines and fallback

The fallback map uses linear longitude/latitude coordinates for exploration, not distance measurement. Natural Earth 1:110m coastlines are local assets. Discontinuities greater than 180° are split; 3D edges are resampled along great circles at steps no larger than 2°.

[Frontend test results](evidence/frontend-unit.xml) cover landmarks, round trips, signs, boundaries, and color bins. [Screenshots](evidence/screenshots/depth-1440.png) show the actual depth view.
