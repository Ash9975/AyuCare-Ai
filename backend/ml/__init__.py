"""Machine-learning layer for symptom recognition.

This package owns everything that touches the shipped SVC model:

* ``build_assets`` -- regenerates the static JSON assets (condition labels and
  the user-facing symptom catalog) straight from the model and the training
  data, so they can never drift apart.
* ``predictor`` -- loads the model, builds the 132-bit feature vector, and
  returns ranked candidate conditions with honest uncertainty signals.
* ``validate_model`` -- independent evaluation that replaces the misleading
  100% figure produced by the original random train/test split.
"""
