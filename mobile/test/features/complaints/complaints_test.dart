import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/api/api_client.dart';
import 'package:p2p_mobile/features/complaints/data/complaints_repository.dart';
import 'package:p2p_mobile/features/complaints/domain/complaints.dart';
import 'package:p2p_mobile/features/complaints/presentation/complaints_screen.dart';
import 'package:p2p_mobile/features/messages/domain/messages.dart';
import 'package:p2p_mobile/l10n/app_localizations.dart';
import 'package:p2p_mobile/l10n/app_localizations_en.dart';
import 'package:p2p_mobile/l10n/app_localizations_ne.dart';

import '../registration/fakes.dart';
import '../registration/registration_flow_test.dart'
    show choose, fill, openFromHome, pumpApp, tapText;

final l10n = AppLocalizationsEn();
final day = DateTime(2027, 1, 24);

Complaint aComplaint({String answer = ''}) => Complaint(
  id: 'c1',
  topic: ComplaintTopic.payment,
  text: 'My payment is not shown.',
  sentOn: day,
  dueOn: DateTime(2027, 1, 31),
  answer: answer,
  answeredOn: answer.isEmpty ? null : DateTime(2027, 1, 26),
);

class FakeComplaints implements ComplaintsRepository {
  FakeComplaints([this.all = const []]);
  List<Complaint> all;
  Object? error;
  final sent = <(String, String)>[];

  @override
  Future<List<Complaint>> complaints() async => all;

  @override
  Future<Complaint> complaint(String id) async => all.first;

  @override
  Future<Complaint> send(ComplaintTopic topic, String text) async {
    if (error != null) throw error!;
    sent.add((topic.key, text));
    return (all = [aComplaint()]).first;
  }
}

void main() {
  Future<void> open(
    WidgetTester tester,
    FakeComplaints complaints, {
    FakeMessages? messages,
    String language = 'en',
    Size size = const Size(800, 3200),
    double textScale = 1,
    String? title,
  }) async {
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {'Borrower'})),
      session: FakeSessionStore(token: 't'),
      complaints: complaints,
      messages: messages,
      language: language,
      size: size,
      textScale: textScale,
    );
    if (messages != null) return;
    await openFromHome(
      tester,
      title ?? l10n.complaintsTitle,
      lookupAppLocalizations(Locale(language)),
    );
  }

  testWidgets('sending a complaint', (tester) async {
    final complaints = FakeComplaints();
    await open(tester, complaints);
    expect(find.text(l10n.noComplaints), findsOneWidget);
    await tapText(tester, l10n.complaintNew);

    await tapText(tester, l10n.complaintSend);
    expect(find.text(l10n.fieldRequired), findsNWidgets(2));
    await choose(tester, l10n.complaintTopic, l10n.topicPayment);
    await fill(tester, l10n.complaintText, ' My payment is not shown. ');
    complaints.error = ApiException(500, '');
    await tapText(tester, l10n.complaintSend);
    expect(complaints.sent, isEmpty);
    complaints.error = null;
    await tapText(tester, l10n.complaintSend); // the text is still there
    expect(complaints.sent, [('PAYMENT', 'My payment is not shown.')]);
    expect(
      find.text(l10n.complaintDue('31 Jan 2027 (17 Magh 2083 BS)')),
      findsOneWidget,
    );

    await tapText(tester, 'Back');
    expect(find.text(l10n.complaintOpen), findsOneWidget); // in the list
  });

  testWidgets('a message opens the answer', (tester) async {
    await open(
      tester,
      FakeComplaints([aComplaint(answer: 'It is there now.')]),
      messages: FakeMessages([
        Message(
          id: 1,
          code: 'complaint_answered',
          text: 'plain',
          sentOn: day,
          isRead: false,
          about: 'complaint',
          aboutId: 'c1',
          data: const {'until': '2027-01-24'},
        ),
      ]),
    );
    await openFromHome(tester, 'Messages');
    await tapText(
      tester,
      l10n.messageComplaintAnswered('24 Jan 2027 (10 Magh 2083 BS)'),
    );
    expect(find.text('It is there now.'), findsOneWidget);
    expect(find.text('My payment is not shown.'), findsOneWidget);
    expect(find.byIcon(Icons.schedule), findsNothing);
  });

  test('reads what the server sends, and every topic has a text', () {
    final read = Complaint.fromJson({
      'id': 'c1',
      'topic': 'STAFF',
      'text': 'a',
      'status': 'OPEN',
      'sent_on': '2027-01-24',
      'due_on': '2027-01-31',
      'answer': '',
      'answered_on': null,
    });
    expect((read.topic, read.answeredOn), (ComplaintTopic.staff, null));
    for (final texts in [l10n, AppLocalizationsNe()]) {
      for (final topic in ComplaintTopic.values) {
        expect(topicText(texts, topic), isNotEmpty);
      }
    }
  });

  testWidgets('fits a small phone in Nepali with large text', (tester) async {
    final ne = AppLocalizationsNe();
    await open(
      tester,
      FakeComplaints([aComplaint()]),
      language: 'ne',
      title: ne.complaintsTitle,
      size: const Size(320, 568),
      textScale: 1.5,
    );
    expect(tester.takeException(), isNull);
    await tester.ensureVisible(find.text(ne.complaintNew));
    await tester.pumpAndSettle();
    await tapText(tester, ne.complaintNew);
    expect(find.text(ne.complaintTopic), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
