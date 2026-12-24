/// Mirrors /api/notifications/ in docs/openapi.yaml. Shown as "Messages".
library;

class Message {
  const Message({
    required this.id,
    required this.code,
    required this.text,
    required this.sentOn,
    required this.isRead,
    this.data = const {},
    this.about = '',
    this.aboutId,
  });

  factory Message.fromJson(Map<String, dynamic> json) => Message(
    id: json['id'] as int,
    code: json['code'] as String,
    text: json['text'] as String,
    sentOn: DateTime.parse(json['sent_on'] as String),
    isRead: json['is_read'] as bool,
    data: (json['data'] as Map<String, dynamic>).cast<String, String>(),
    about: json['about'] as String,
    aboutId: json['about_id'] as String?,
  );

  final int id;
  final String code;

  /// Plain English, for a code this version of the app does not know.
  final String text;
  final DateTime sentOn;
  final bool isRead;

  /// The amounts in the text.
  final Map<String, String> data;

  /// What a tap opens: "borrow", "lend", "pledge", "loan",
  /// "lent" or "complaint", with its id.
  final String about;
  final String? aboutId;

  /// Null when there is nothing this version of the app can open.
  (String, String)? get target => switch ((about, aboutId)) {
    (
      'borrow' || 'lend' || 'pledge' || 'loan' || 'lent' || 'complaint',
      final id?,
    ) =>
      (about, id),
    _ => null,
  };
}
