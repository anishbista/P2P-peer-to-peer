import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'core/theme/app_theme.dart';
import 'features/health/presentation/home_screen.dart';

void main() {
  runApp(const ProviderScope(child: P2PApp()));
}

class P2PApp extends StatelessWidget {
  const P2PApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'P2P',
      theme: buildAppTheme(),
      home: const HomeScreen(),
    );
  }
}
