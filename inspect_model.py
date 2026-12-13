import tensorflow as tf

MODEL_PATH = "models/age_gender_model.keras"

print("\n" + "=" * 60)
print("AGESENSE AI - MODEL INSPECTION")
print("=" * 60)

try:
    print("\n1. Loading trained model...")

    model = tf.keras.models.load_model(
        MODEL_PATH,
        compile=False
    )

    print("\nMODEL LOADED SUCCESSFULLY!")

    print("\n2. MODEL INPUT SHAPE:")
    print(model.input_shape)

    print("\n3. MODEL OUTPUT SHAPE:")
    print(model.output_shape)

    print("\n4. MODEL SUMMARY:")
    model.summary()

    print("\n5. LAST FIVE LAYERS:")

    for layer in model.layers[-5:]:
        print(layer.name, layer.output.shape)

    print("\n6. MODEL INSPECTION COMPLETED!")

except Exception as error:
    print("\nMODEL INSPECTION FAILED!")
    print("Error:", error)
