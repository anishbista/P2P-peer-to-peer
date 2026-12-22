/// Mirrors `Health` in docs/openapi.yaml.
class Health {
  const Health({required this.status, required this.debug});

  factory Health.fromJson(Map<String, dynamic> json) =>
      Health(status: json['status'] as String, debug: json['debug'] as bool);

  final String status;
  final bool debug;

  bool get isOk => status == 'ok';
}
