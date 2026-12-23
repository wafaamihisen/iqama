import 'package:flutter_test/flutter_test.dart';
import 'package:iqama_mobile/screens/login.dart';
import 'package:flutter/material.dart';

void main() {
  testWidgets('login screen shows fields', (tester) async {
    await tester.pumpWidget(MaterialApp(home: LoginScreen(onLogin: (_) {})));
    expect(find.text('اسم المستخدم'), findsOneWidget);
    expect(find.text('كلمة المرور'), findsOneWidget);
  });
}
