"""Shared figure style."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"

plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 10, "axes.edgecolor": "#c2c2c2",
    "axes.labelcolor": MUTED, "axes.titlecolor": INK, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": False,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "lines.linewidth": 2,
    "savefig.dpi": 160,
})


def show_grey(axis, image, title="", vmin=0, vmax=255):
    """Show an image with square pixels and no smoothing by the plotting library."""
    axis.imshow(image, cmap="gray", vmin=vmin, vmax=vmax, interpolation="nearest")
    axis.set_title(title)
    axis.set_xticks([])
    axis.set_yticks([])
    for spine in axis.spines.values():
        spine.set_visible(False)


def show_spectrum(axis, spectrum, title="", vmax=None, limit=0.5):
    """Show a centred spectrum with axes in cycles/pixel of the original image."""
    axis.imshow(spectrum, cmap="gray", vmin=0, vmax=vmax, interpolation="nearest",
                extent=(-limit, limit, limit, -limit))
    axis.set_title(title)
    axis.set_xticks([-limit, 0, limit], [f"{-limit:g}", "0", f"{limit:g}"])
    axis.set_yticks([-limit, 0, limit], [f"{-limit:g}", "0", f"{limit:g}"])
