import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
import cv2
import numpy as np
import matplotlib.pyplot as plt
import os

# Define dataset paths
train_dir = r"C:\Project 2.0\rice-leaf-diseases-prediction\dataset\train"
test_dir = r"C:\Project 2.0\rice-leaf-diseases-prediction\dataset\test"

# Read class labels
train_labels = sorted(os.listdir(train_dir))
test_labels = sorted(os.listdir(test_dir))

print('Train Class Labels:', train_labels)
print('Test Class Labels:', test_labels)

# Define class names
class_names = ['Bacterial Leaf Blight', 'Brown Spot', 'Healthy Rice Leaf', 'Leaf Blast']

# Set image size and batch size
image_size = (800, 800)
batch_size = 32

# Image preprocessing and augmentation
train_datagen = ImageDataGenerator(
    rescale=1./255,
    rotation_range=20,
    horizontal_flip=True
)

test_datagen = ImageDataGenerator(rescale=1./255)

# Load training data
train_generator = train_datagen.flow_from_directory(
    train_dir,
    target_size=image_size,
    batch_size=batch_size,
    class_mode='categorical',
    classes=class_names
)

# Load testing data
test_generator = test_datagen.flow_from_directory(
    test_dir,
    target_size=image_size,
    batch_size=batch_size,
    class_mode='categorical',
    classes=class_names
)

# Print labels
print("Train Labels:")
print(train_generator.classes)

print("Test Labels:")
print(test_generator.classes)

# Visualize sample images
num_samples_per_class = 3
images, labels = next(test_generator)

fig, axes = plt.subplots(len(class_names), num_samples_per_class, figsize=(10, 10))

for i, ax_row in enumerate(axes):
    class_images = images[np.argmax(labels, axis=1) == i]
    class_name = class_names[i]

    num_samples = min(num_samples_per_class, class_images.shape[0])

    for j in range(num_samples):
        ax_row[j].imshow(class_images[j])
        ax_row[j].axis('off')
        ax_row[j].set_title(class_name)

    for j in range(num_samples, num_samples_per_class):
        ax_row[j].remove()

plt.tight_layout()
plt.show()

# Define CNN model
model = tf.keras.models.Sequential([
    tf.keras.layers.Conv2D(32, (3, 3), activation='relu', input_shape=(800, 800, 3)),
    tf.keras.layers.MaxPooling2D((2, 2)),
    tf.keras.layers.Conv2D(64, (3, 3), activation='relu'),
    tf.keras.layers.MaxPooling2D((2, 2)),
    tf.keras.layers.Conv2D(128, (3, 3), activation='relu'),
    tf.keras.layers.MaxPooling2D((2, 2)),
    tf.keras.layers.Flatten(),
    tf.keras.layers.Dense(128, activation='relu'),
    tf.keras.layers.Dense(4, activation='softmax')  # 4 classes
])

# Print model summary
model.summary()

# Compile model
model.compile(optimizer='adam',
              loss='categorical_crossentropy',
              metrics=['accuracy'])

# Train the model and capture history
history = model.fit(train_generator, epochs=40, validation_data=test_generator)

# Plot training/validation loss
plt.plot(history.history['loss'], label='Training Loss')
plt.plot(history.history['val_loss'], label='Validation Loss')
plt.title('Training and Validation Loss Curves')
plt.xlabel('Epoch')
plt.ylabel('Loss')
plt.legend()
plt.grid()
plt.savefig(r"C:\Project 2.0\rice-leaf-diseases-prediction\loss_curve.png")
plt.show()

# Plot training/validation accuracy
plt.plot(history.history['accuracy'], label='Training Accuracy')
plt.plot(history.history['val_accuracy'], label='Validation Accuracy')
plt.title('Training and Validation Accuracy Curves')
plt.xlabel('Epoch')
plt.ylabel('Accuracy')
plt.legend()
plt.grid()
plt.savefig(r"C:\Project 2.0\rice-leaf-diseases-prediction\accuracy_curve.png")
plt.show()
