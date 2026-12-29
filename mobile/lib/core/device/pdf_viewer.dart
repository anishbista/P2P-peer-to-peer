import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:pdfx/pdfx.dart';

import '../../l10n/app_localizations.dart';
import '../theme/look.dart';
import '../theme/tokens.dart';
import '../widgets/notice.dart';

/// Shows a PDF that is only in memory: it is never saved on the phone.
class PdfViewer extends StatefulWidget {
  const PdfViewer(this.bytes, {super.key, required this.onShown});
  final Uint8List bytes;

  /// The pages are on the screen now.
  final VoidCallback onShown;

  @override
  State<PdfViewer> createState() => _PdfViewerState();
}

class _PdfViewerState extends State<PdfViewer> {
  late final _controller = PdfControllerPinch(
    document: PdfDocument.openData(widget.bytes),
  );

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => PdfViewPinch(
    controller: _controller,
    onDocumentLoaded: (_) => widget.onShown(),
    builders: PdfViewPinchBuilders<DefaultBuilderOptions>(
      options: const DefaultBuilderOptions(),
      documentLoaderBuilder: (_) =>
          Center(child: CircularProgressIndicator(color: context.look.copper)),
      errorBuilder: (context, _) => Padding(
        padding: const EdgeInsets.all(AppSpacing.s4),
        child: Notice.error(AppLocalizations.of(context).pdfFailed),
      ),
    ),
  );
}

typedef BuildPdfViewer = Widget Function(Uint8List bytes, VoidCallback onShown);

final pdfViewerProvider = Provider<BuildPdfViewer>(
  (ref) =>
      (bytes, onShown) => PdfViewer(bytes, onShown: onShown),
);
