import 'package:file_selector/file_selector.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Returns the PDF's file path, or null if the user cancelled.
class PdfPicker {
  static const _pdf = XTypeGroup(
    label: 'PDF',
    extensions: ['pdf'],
    mimeTypes: ['application/pdf'],
    uniformTypeIdentifiers: ['com.adobe.pdf'],
  );

  Future<String?> pick() async =>
      (await openFile(acceptedTypeGroups: const [_pdf]))?.path;
}

final pdfPickerProvider = Provider<PdfPicker>((ref) => PdfPicker());
