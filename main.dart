import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

void main() {
  runApp(const VotingApp());
}

class VotingApp extends StatelessWidget {
  const VotingApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Promise Voting Mobile',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.deepPurple),
        useMaterial3: true,
      ),
      home: const LoginPage(),
    );
  }
}

class LoginPage extends StatefulWidget {
  const LoginPage({super.key});

  @override
  State<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends State<LoginPage> {
  final TextEditingController _emailController = TextEditingController();
  final TextEditingController _passwordController = TextEditingController();
  final TextEditingController _adminCodeController = TextEditingController();
  bool _adminMode = false;
  String _error = '';

  void _signIn() {
    setState(() => _error = '');

    if (_adminMode) {
      if (_adminCodeController.text.trim() == 'PROMISE2026') {
        Navigator.pushReplacement(
          context,
          MaterialPageRoute(builder: (_) => const AdminDashboard()),
        );
      } else {
        setState(() => _error = 'Invalid admin code');
      }
      return;
    }

    if (_emailController.text.isEmpty || _passwordController.text.isEmpty) {
      setState(() => _error = 'Enter email and password');
      return;
    }

    Navigator.pushReplacement(
      context,
      MaterialPageRoute(builder: (_) => const StudentVotingPage()),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Promise Voting App')),
      body: Padding(
        padding: const EdgeInsets.all(16.0),
        child: ListView(
          children: <Widget>[
            const SizedBox(height: 16),
            const Text('Login', style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold)),
            const SizedBox(height: 8),
            const Text('Choose Student or Admin to begin', style: TextStyle(fontSize: 16)),
            const SizedBox(height: 24),
            SwitchListTile(
              title: const Text('Admin mode'),
              value: _adminMode,
              onChanged: (value) => setState(() => _adminMode = value),
            ),
            const SizedBox(height: 8),

            if (!_adminMode) ...[
              TextField(
                controller: _emailController,
                decoration: const InputDecoration(labelText: 'Student email'),
              ),
              const SizedBox(height: 16),
              TextField(
                controller: _passwordController,
                obscureText: true,
                decoration: const InputDecoration(labelText: 'Password'),
              ),
            ] else ...[
              TextField(
                controller: _adminCodeController,
                decoration: const InputDecoration(labelText: 'Admin code'),
              ),
            ],
            const SizedBox(height: 16),
            ElevatedButton(onPressed: _signIn, child: const Text('Login')),
            if (_error.isNotEmpty) ...[
              const SizedBox(height: 16),
              Text(_error, style: const TextStyle(color: Colors.red)),
            ],
          ],
        ),
      ),
    );
  }
}

final List<Map<String, Object>> candidates = [
  {
    'name': 'Esther Wanjiku',
    'position': 'Head Prefect',
    'photo': 'https://randomuser.me/api/portraits/women/68.jpg',
    'subject': 'PCM',
  },
  {
    'name': 'David Kimani',
    'position': 'Sports Minister',
    'photo': 'https://randomuser.me/api/portraits/men/45.jpg',
    'subject': 'PMCs',
  },
  {
    'name': 'Mercy Nyaga',
    'position': 'Academic Minister',
    'photo': 'https://randomuser.me/api/portraits/women/56.jpg',
    'subject': 'PCB',
  },
  {
    'name': 'Mark Otieno',
    'position': 'Discipline Minister',
    'photo': 'https://randomuser.me/api/portraits/men/54.jpg',
    'subject': 'PCM',
  },
];

class StudentVotingPage extends StatefulWidget {
  const StudentVotingPage({super.key});

  @override
  State<StudentVotingPage> createState() => _StudentVotingPageState();
}

class _StudentVotingPageState extends State<StudentVotingPage> {
  final Map<String, int> _votes = {};
  String _message = '';

  void _voteFor(Map<String, Object> candidate) {
    setState(() {
      String name = candidate['name'] as String;
      _votes[name] = (_votes[name] ?? 0) + 1;
      _message = 'Your vote for $name has been recorded.';
    });
  }

  Future<void> _sync() async {
    const uri = 'http://10.0.2.2:5000/admin/export-results';
    try {
      final response = await http.get(Uri.parse(uri));
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        setState(() => _message = 'Synced votes from backend. ${data['votes']?.length ?? 0} records');
      } else {
        setState(() => _message = 'Sync failed: ${response.statusCode}');
      }
    } catch (e) {
      setState(() => _message = 'Sync error: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Student Voting'), actions: [
        IconButton(onPressed: _sync, icon: const Icon(Icons.sync)),
      ]),
      body: ListView(
        padding: const EdgeInsets.all(12),
        children: [
          const Text('Available Candidates', style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
          const SizedBox(height: 12),
          ...candidates.map((candidate) {
            return Card(
              elevation: 3,
              margin: const EdgeInsets.symmetric(vertical: 8),
              child: ListTile(
                leading: CircleAvatar(backgroundImage: NetworkImage(candidate['photo'] as String)),
                title: Text('${candidate['name']} (${candidate['subject']})'),
                subtitle: Text(candidate['position'] as String),
                trailing: ElevatedButton(onPressed: () => _voteFor(candidate), child: const Text('Vote')),
              ),
            );
          }).toList(),
          const SizedBox(height: 12),
          const Text('Vote Summary', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          if (_votes.isEmpty) const Text('No votes yet') else ..._votes.entries.map((e) => Text('${e.key}: ${e.value}')), 
          if (_message.isNotEmpty) ...[
            const SizedBox(height: 12),
            Text(_message, style: const TextStyle(fontSize: 16, color: Colors.green)),
          ],
        ],
      ),
    );
  }
}

class AdminDashboard extends StatefulWidget {
  const AdminDashboard({super.key});

  @override
  State<AdminDashboard> createState() => _AdminDashboardState();
}

class _AdminDashboardState extends State<AdminDashboard> {
  String _status = '';

  Future<void> _clearVotes() async {
    const uri = 'http://10.0.2.2:5000/admin/clear-results';
    try {
      final response = await http.post(Uri.parse(uri), headers: {'Content-Type': 'application/json'}, body: '{"admin_code":"PROMISE2026"}');
      if (response.statusCode == 200) {
        setState(() => _status = 'Results cleared successfully');
      } else {
        setState(() => _status = 'Clear failed: ${response.statusCode}');
      }
    } catch (e) {
      setState(() => _status = 'Error: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Admin Dashboard')),
      body: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('Admin Tools', style: TextStyle(fontSize: 25, fontWeight: FontWeight.bold)),
            const SizedBox(height: 20),
            ElevatedButton(onPressed: _clearVotes, child: const Text('Clear Results')),
            const SizedBox(height: 16),
            if (_status.isNotEmpty) Text(_status, style: const TextStyle(color: Colors.green)),
            const SizedBox(height: 24),
            ElevatedButton(onPressed: () {
              Navigator.push(context, MaterialPageRoute(builder: (_) => const CandidateRegistrationPage()));
            }, child: const Text('Register New Candidate')),
            const SizedBox(height: 16),
            ElevatedButton(onPressed: () {
              Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => const StudentVotingPage()));
            }, child: const Text('Open Student Voting')),
          ],
        ),
      ),
    );
  }
}

class CandidateRegistrationPage extends StatefulWidget {
  const CandidateRegistrationPage({super.key});

  @override
  State<CandidateRegistrationPage> createState() => _CandidateRegistrationPageState();
}

class _CandidateRegistrationPageState extends State<CandidateRegistrationPage> {
  final TextEditingController _nameController = TextEditingController();
  final TextEditingController _positionController = TextEditingController();
  final TextEditingController _photoController = TextEditingController();
  String _subject = 'PCM';
  String _message = '';

  void _register() {
    final name = _nameController.text.trim();
    final position = _positionController.text.trim();
    final photo = _photoController.text.trim();

    if (name.isEmpty || position.isEmpty || photo.isEmpty) {
      setState(() => _message = 'Please fill all fields');
      return;
    }

    setState(() {
      candidates.add({
        'name': name,
        'position': position,
        'photo': photo,
        'subject': _subject,
      });
      _message = 'Candidate "$name" registered successfully';
      _nameController.clear();
      _positionController.clear();
      _photoController.clear();
      _subject = 'PCM';
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Register Candidate')),
      body: Padding(
        padding: const EdgeInsets.all(16.0),
        child: ListView(
          children: [
            TextField(controller: _nameController, decoration: const InputDecoration(labelText: 'Candidate Name')),
            const SizedBox(height: 12),
            TextField(controller: _positionController, decoration: const InputDecoration(labelText: 'Position')),
            const SizedBox(height: 12),
            TextField(controller: _photoController, decoration: const InputDecoration(labelText: 'Photo URL')),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              value: _subject,
              decoration: const InputDecoration(labelText: 'Subject Combination'),
              items: const [
                DropdownMenuItem(value: 'PCM', child: Text('PCM')),
                DropdownMenuItem(value: 'PMCs', child: Text('PMCs')),
                DropdownMenuItem(value: 'PCB', child: Text('PCB')),
              ],
              onChanged: (value) {
                if (value != null) {
                  setState(() => _subject = value);
                }
              },
            ),
            const SizedBox(height: 20),
            ElevatedButton(onPressed: _register, child: const Text('Save Candidate')),
            const SizedBox(height: 12),
            if (_message.isNotEmpty) Text(_message, style: const TextStyle(color: Colors.green)),
            const SizedBox(height: 20),
            OutlinedButton(onPressed: () => Navigator.pop(context), child: const Text('Back to Admin')),
          ],
        ),
      ),
    );
  }
}
