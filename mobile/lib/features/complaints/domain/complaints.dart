/// Mirrors /api/complaints/ in docs/openapi.yaml.
library;

enum ComplaintTopic {
  payment('PAYMENT'),
  loan('LOAN'),
  account('ACCOUNT'),
  staff('STAFF'),
  other('OTHER');

  const ComplaintTopic(this.key);
  final String key;

  static ComplaintTopic fromKey(String key) =>
      values.firstWhere((topic) => topic.key == key);
}

class Complaint {
  const Complaint({
    required this.id,
    required this.topic,
    required this.text,
    required this.sentOn,
    required this.dueOn,
    this.answer = '',
    this.answeredOn,
  });

  factory Complaint.fromJson(Map<String, dynamic> json) => Complaint(
    id: json['id'] as String,
    topic: ComplaintTopic.fromKey(json['topic'] as String),
    text: json['text'] as String,
    sentOn: DateTime.parse(json['sent_on'] as String),
    dueOn: DateTime.parse(json['due_on'] as String),
    answer: json['answer'] as String,
    answeredOn: json['answered_on'] == null
        ? null
        : DateTime.parse(json['answered_on'] as String),
  );

  final String id;
  final ComplaintTopic topic;
  final String text;
  final DateTime sentOn;

  /// The last day for our team to answer.
  final DateTime dueOn;
  final String answer;

  /// Null while there is no answer.
  final DateTime? answeredOn;
}
