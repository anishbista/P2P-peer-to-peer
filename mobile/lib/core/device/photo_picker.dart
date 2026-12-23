import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';

/// Returns the photo's file path, or null if the user cancelled.
class PhotoPicker {
  final _picker = ImagePicker();

  Future<String?> pick({required bool fromCamera}) async {
    // Resizing keeps uploads well under the server's 5 MB limit.
    final photo = await _picker.pickImage(
      source: fromCamera ? ImageSource.camera : ImageSource.gallery,
      maxWidth: 2000,
      maxHeight: 2000,
      imageQuality: 85,
    );
    return photo?.path;
  }
}

final photoPickerProvider = Provider<PhotoPicker>((ref) => PhotoPicker());
