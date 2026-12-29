import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../l10n/app_localizations.dart';
import '../../registration/data/registration_controller.dart';
import '../../registration/presentation/error_text.dart';
import '../../registration/presentation/registration_scaffold.dart';

/// Frame of every page about requests: Back, language, and out when the
/// session ends. As a tab of the home there is nothing to go back to.
class RequestsPage extends ConsumerWidget {
  const RequestsPage({super.key, required this.body});
  final Widget body;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    ref.listen(registrationProvider, (_, next) {
      if (next is AsyncData && next.value == null) {
        Navigator.of(context).popUntil((route) => route.isFirst);
      }
    });
    return RegistrationScaffold(
      onBack: ModalRoute.of(context)?.canPop ?? false
          ? () => Navigator.of(context).maybePop()
          : null,
      body: body,
    );
  }
}

/// Shows [data] once it is there; until then a spinner, or what went wrong.
class Loaded<T> extends StatelessWidget {
  const Loaded({
    super.key,
    required this.value,
    required this.icon,
    required this.title,
    required this.onRetry,
    required this.data,
  });

  final AsyncValue<T> value;
  final IconData icon;
  final String title;
  final VoidCallback onRetry;
  final Widget Function(T value) data;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return value.when(
      data: data,
      loading: () =>
          Center(child: CircularProgressIndicator(color: context.look.copper)),
      error: (error, _) => SheetPage(
        hero: PageHeading(icon: icon, title: title),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Notice.error(errorText(l10n, error)),
            FilledButton(onPressed: onRetry, child: Text(l10n.retryButton)),
          ],
        ),
      ),
    );
  }
}

/// Labels on the left, values on the right.
class DetailCard extends StatelessWidget {
  const DetailCard(this.rows, {super.key});
  final List<(String, String)> rows;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return Card(
      child: Column(
        children: [
          for (final (index, (label, value)) in rows.indexed) ...[
            if (index > 0) const Divider(),
            Padding(
              padding: const EdgeInsets.symmetric(
                horizontal: AppSpacing.s4,
                vertical: AppSpacing.s3,
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(child: Text(label, style: text.bodySmall)),
                  const SizedBox(width: AppSpacing.s4),
                  Expanded(
                    flex: 2,
                    child: Text(
                      value,
                      textAlign: TextAlign.end,
                      style: text.bodyLarge,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

Future<void> openPage(BuildContext context, Widget page) =>
    Navigator.of(context).push(MaterialPageRoute(builder: (_) => page));

Future<void> replacePage(BuildContext context, Widget page) => Navigator.of(
  context,
).pushReplacement(MaterialPageRoute(builder: (_) => page));

/// Asks once more before something that matters. Closing it means no.
Future<bool> confirm(
  BuildContext context, {
  required String title,
  required String body,
  required String no,
  required String yes,
}) async =>
    await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(title),
        content: Text(body),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(no),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(yes),
          ),
        ],
      ),
    ) ??
    false;
