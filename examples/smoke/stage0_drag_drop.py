# ---
# jupyter:
#   jupytext:
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.4
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Phase 0 literal notebook drag/drop spike
#
# Drag **Glucose** or **Galactose** from the external palette into the Cytoscape
# canvas. Keyboard users can use each fragment's **Add** button. Select exact
# endpoint sites in the semantic edge form; the lists below the canvas expose
# the same state without requiring canvas perception.

# %%
import networkx as nx
from IPython.display import display

from spikes.widget import DEFAULT_FRAGMENTS, NotebookGraphEditor

# %%
chemistry_graph = nx.Graph()
fragment_specs = tuple(
    spec for spec in DEFAULT_FRAGMENTS if spec["fragment_id"] in {"glucose", "galactose"}
)
assert {spec["label"] for spec in fragment_specs} == {"Glucose", "Galactose"}
editor = NotebookGraphEditor(chemistry_graph, fragments=fragment_specs)
display(editor)

# %% [markdown]
# After interacting above, inspect only Python's canonical NetworkX chemistry
# state. This cell remains valid during noninteractive notebook execution.

# %%
if editor.graph.number_of_edges():
    assert editor.graph is chemistry_graph
    for first, second, data in editor.graph.edges(data=True):
        assert {endpoint["node_id"] for endpoint in data["endpoints"]} == {first, second}
        assert all(endpoint["site_id"] in {"O1", "O4", "O6"} for endpoint in data["endpoints"])
        print(data["edge_id"], data["endpoints"])
else:
    print("No interactive edge exists yet; drag/add two fragments and submit exact sites above.")

# %%
editor.snapshot
