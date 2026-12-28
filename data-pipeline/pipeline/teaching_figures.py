"""Shared export layout for the bilingual teaching notebooks."""


def finish_figure(fig, ax, *, stacked=False):
    """Place titles and legends outside the data area at notebook export size."""
    title = ax.get_title()
    ax.set_title("")
    handles, labels = [], []
    for axis in fig.axes:
        legend = axis.get_legend()
        if legend is not None:
            handles.extend(legend.legend_handles)
            labels.extend(text.get_text() for text in legend.get_texts())
            legend.remove()
        axis.yaxis.label.set_size(11)
        axis.tick_params(labelsize=10)
    fig.set_layout_engine(None)
    fig.set_size_inches(8, 5.2)
    fig.suptitle(title, fontsize=15, y=0.98, wrap=True)
    if handles:
        fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.90),
                   ncol=min(3, len(handles)), fontsize=11, frameon=False)
    if stacked:
        fig.axes[0].tick_params(labelbottom=False)
        fig.subplots_adjust(left=0.20, right=0.96, top=0.82, bottom=0.13, hspace=0.72)
    else:
        fig.subplots_adjust(left=0.32, right=0.84 if len(fig.axes) > 1 else 0.96,
                            bottom=0.22, top=0.70 if handles else 0.80)
