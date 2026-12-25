# Parametric bike cargo cage / bottle mount

![GUI screenshot](docs/gui.png)

A free generator for 3D-printable bike cargo cages and bottle mounts. Pick the
size that fits your bottle or gear, preview the result in 3D and save a model
for your 3D printer.

This project is inspired by the awesome parametric bike cargo cage generator
at [orof.net](https://orof.net/). Many thanks to its creator for building such
a useful tool for cyclists and makers.

## Download and run

1. Open the [latest release](https://github.com/keton/cargo-cage-generator/releases/latest).
2. Download the file for your computer:
   - **Windows:** `cargo-cage-gui.exe`
   - **Linux:** `cargo-cage-gui`
3. Run it. The generator is a single file, so there is nothing to install.
   - On Windows, double-click `cargo-cage-gui.exe`. If Windows shows a warning
     about an unrecognised app, choose **More info** and **Run anyway**.
   - On Linux, open a terminal in the folder where you downloaded it, make the
     file executable with `chmod +x cargo-cage-gui`, then run
     `./cargo-cage-gui` or double-click the file.

Each launch takes a few seconds while the app unpacks itself.

## Using the generator

The window has a control panel on the left and a 3D preview on the right. The
panel is split into three tabs:

- **Main** sets the overall size, how far the cage wraps around the load and
  whether it has a bottom shelf.
- **Slots** controls the strap slots and the shallow recess in the centre.
- **Rail & Mount** controls the rear mounting rail and its keyhole slots.

Move a slider, or type a number and press Enter (or click elsewhere), to change
the model. The preview updates automatically. Drag in the preview to rotate it
and use the mouse wheel to zoom. The line below the preview shows the size,
volume and number of triangles.

To save a model, click **Export STEP + STL…** and choose a file name. The app
writes a `.stl` file for your 3D printing slicer and a `.step` file for CAD
software. **Reset defaults** puts every control back to its starting value,
and **Reset view** returns the preview to its starting angle and zoom.

## Choosing a size

- **Bottle:** measure the bottle's diameter and set **Radius** to about half
  of it. Set **Width** to roughly 80 mm (more for a larger bottle) and
  **Height** to the length you want to support. A **Thickness** of 3 mm is a
  good starting point, and **Bottom shelf** adds extra support.
- **Nalgene bottle:** width 80, height 200, radius 45, thickness 3, with the
  bottom shelf on.
- **70 mm bottle:** width 80, height 200, radius 35, thickness 3, with the
  bottom shelf on. Set **Wrap %** to 60 so the cage grips past the bottle's
  widest point.
- **Cargo or dry bag:** set **Radius** to half the loaded diameter, **Width**
  to 80–100 mm or more and **Height** to the length you want to carry. A
  bottom shelf helps for loads above about 450 g.

The numeric boxes accept values beyond the slider ranges. Out-of-range values
are highlighted, and the status line explains any combination that cannot be
built.

## More information

- [Detailed GUI and command line guide](docs/usage.md)
- [How the model is built and how it compares to Orof](docs/geometry.md)
- [Development and checks](docs/development.md)
- [Building the standalone binaries](docs/packaging.md)
