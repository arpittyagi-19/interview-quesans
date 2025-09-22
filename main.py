#!/usr/bin/env python3
"""
Simple Text-Based Interview Application
Focus on text Q&A with dynamic question generation
"""

import os
import json
from datetime import datetime
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

class SimpleInterviewApp:
    def __init__(self):
        # Configure Gemini API
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            print("❌ Error: GEMINI_API_KEY not found in .env file")
            print("Please create a .env file with your Gemini API key:")
            print("GEMINI_API_KEY=your_api_key_here")
            exit(1)
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')
        
        # Interview data
        self.conversation = []
        self.questions_asked = set()
        self.resume_data = None
        self.max_questions = 8
        
        print("🎯 Simple AI Interview Assistant")
        print("=" * 50)
    
    def get_resume_text(self):
        """Get resume text from user"""
        print("\n📄 Resume Input")
        print("You can either:")
        print("1. Paste your resume text directly")
        print("2. Type 'file' to upload a file")
        
        choice = input("\nEnter choice (1 or file): ").strip().lower()
        
        if choice == 'file':
            return self.load_resume_from_file()
        else:
            print("\n📝 Paste your resume text below (press Enter twice when done):")
            lines = []
            while True:
                line = input()
                if line == "" and len(lines) > 0:
                    break
                lines.append(line)
            
            resume_text = "\n".join(lines)
            if len(resume_text.strip()) < 50:
                print("⚠️  Resume seems too short. Please provide more details.")
                return self.get_resume_text()
            
            return resume_text
    
    def load_resume_from_file(self):
        """Load resume from file"""
        file_path = input("Enter file path: ").strip()
        
        if not os.path.exists(file_path):
            print("❌ File not found!")
            return self.get_resume_text()
        
        try:
            # Simple text file reading
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if content.strip():
                print(f"✅ Resume loaded ({len(content)} characters)")
                return content
            else:
                print("❌ File is empty!")
                return self.get_resume_text()
                
        except Exception as e:
            print(f"❌ Error reading file: {e}")
            return self.get_resume_text()
    
    def analyze_resume(self, resume_text):
        """Analyze resume using Gemini"""
        print("\n🔍 Analyzing resume...")
        
        prompt = f"""
        Analyze this resume and extract key information:

        {resume_text}

        Provide a JSON response with:
        {{
            "name": "candidate name",
            "role": "primary job role/title",
            "experience_level": "junior/mid/senior",
            "skills": ["skill1", "skill2", "skill3"],
            "technologies": ["tech1", "tech2", "tech3"],
            "experience_years": estimated_years,
            "key_strengths": ["strength1", "strength2"]
        }}

        Make sure it's valid JSON format.
        """
        
        try:
            response = self.model.generate_content(prompt)
            result = response.text.strip()
            
            # Clean JSON from response
            if '```json' in result:
                result = result.split('```json')[1].split('```')[0].strip()
            elif '```' in result:
                result = result.split('```')[1].split('```')[0].strip()
            
            self.resume_data = json.loads(result)
            
            print("\n📊 Resume Analysis:")
            print(f"👤 Name: {self.resume_data.get('name', 'Not specified')}")
            print(f"💼 Role: {self.resume_data.get('role', 'Not specified')}")
            print(f"📈 Level: {self.resume_data.get('experience_level', 'Not specified')}")
            print(f"🛠️  Skills: {', '.join(self.resume_data.get('skills', [])[:4])}")
            print(f"💻 Technologies: {', '.join(self.resume_data.get('technologies', [])[:4])}")
            
            return True
            
        except Exception as e:
            print(f"⚠️  Resume analysis failed: {e}")
            # Create basic fallback data
            self.resume_data = {
                "role": "Software Developer",
                "experience_level": "mid",
                "skills": ["Programming", "Problem Solving"],
                "technologies": ["Python", "JavaScript"],
                "experience_years": 2,
                "key_strengths": ["Technical Skills"]
            }
            return True
    
    def generate_first_question(self):
        """Generate the first interview question"""
        print("\n🎤 Starting Interview")
        print("-" * 30)
        
        prompt = f"""
        Generate the first interview question for this candidate:

        Role: {self.resume_data.get('role')}
        Experience Level: {self.resume_data.get('experience_level')}
        Skills: {', '.join(self.resume_data.get('skills', []))}
        Technologies: {', '.join(self.resume_data.get('technologies', []))}

        Generate a warm, opening question that:
        1. Is welcoming and professional
        2. Allows them to introduce themselves
        3. Relates to their background
        4. Sets a positive tone

        Return just the question, no additional text.
        """
        
        try:
            response = self.model.generate_content(prompt)
            question = response.text.strip().replace('"', '').replace("'", "")
            return question
            
        except Exception as e:
            print(f"Question generation error: {e}")
            return "Tell me about yourself and your experience in software development."
    
    def generate_next_question(self, previous_answer):
        """Generate next question based on conversation history"""
        print("\n🤔 Generating next question...")
        
        # Build conversation context
        context = "\n".join([
            f"Q: {item['question']}\nA: {item['answer']}"
            for item in self.conversation
        ])
        
        questions_list = "\n".join([
            f"- {item['question']}"
            for item in self.conversation
        ])
        
        prompt = f"""
        You are conducting a technical interview. Generate the next question based on:

        CANDIDATE PROFILE:
        - Role: {self.resume_data.get('role')}
        - Experience: {self.resume_data.get('experience_level')}
        - Skills: {', '.join(self.resume_data.get('skills', []))}
        - Technologies: {', '.join(self.resume_data.get('technologies', []))}

        CONVERSATION SO FAR:
        {context}

        QUESTIONS ALREADY ASKED:
        {questions_list}

        LAST ANSWER: {previous_answer}

        RULES:
        0. Generate follow up questions from the previous answer, but do not stuck in only one topic.
        1. DO NOT repeat any previously asked question
        2. Build upon the previous answer
        3. Mix technical and behavioral questions
        4. Keep appropriate difficulty level
        5. Ask specific, engaging questions
        6. Avoid yes/no questions

        Generate ONE follow-up question that explores new territory or dives deeper.
        Return just the question, no additional formatting.
        """
        
        try:
            response = self.model.generate_content(prompt)
            question = response.text.strip().replace('"', '').replace("'", "")
            
            # Check if it's too similar to previous questions
            question_lower = question.lower()
            # for prev_q in self.questions_asked:
            #     if len(set(question_lower.split()) & set(prev_q.lower().split())) > 3:
            #         # Too similar, generate fallback
            #         return self.get_fallback_question()
            
            return question
            
        except Exception as e:
            print(f"Question generation error: {e}")
            return self.get_fallback_question()
    
    def get_fallback_question(self):        
        return 
    
    def should_continue_interview(self):
        """Decide if interview should continue"""
        if len(self.conversation) >= self.max_questions:
            return False, f"Maximum {self.max_questions} questions reached"
        
        # Check topic coverage
        topics_covered = 0

        for item in self.conversation:
            answer = item['answer'].lower()
            if any(word in answer for word in ['project', 'built', 'developed', 'created']):
                topics_covered += 1
                break
        
        if topics_covered > 0 and len(self.conversation) >= 5:
            return False, "Sufficient coverage achieved"
        
        return True, ""
    
    def analyze_answer(self, question, answer):
        """Quick analysis of the answer"""
        prompt = f"""
        Quickly analyze this interview answer:
        
        Question: {question}
        Answer: {answer}
        
        Provide a brief assessment (1-2 sentences) focusing on:
        - Relevance to the question
        - Technical depth (if applicable)
        - Communication clarity
        
        Keep it constructive and concise.
        """
        
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except:
            return "Good response - shows relevant experience and clear communication."
    
    def conduct_interview(self):
        """Main interview flow"""
        # Generate first question
        first_question = self.generate_first_question()
        print(f"\n❓ Question 1: {first_question}")
        
        # Get first answer
        first_answer = input("\n💬 Your answer: ").strip()
        
        if not first_answer:
            print("❌ Please provide an answer!")
            return
        
        # Store first Q&A
        self.conversation.append({
            'question': first_question,
            'answer': first_answer,
            'timestamp': datetime.now()
        })
        self.questions_asked.add(first_question)
        
        # Quick feedback
        feedback = self.analyze_answer(first_question, first_answer)
        print(f"\n💡 Quick feedback: {feedback}")
        
        # Continue with dynamic questions
        question_number = 2
        
        while question_number <= self.max_questions:
            # Check if should continue
            should_continue, reason = self.should_continue_interview()
            if not should_continue:
                print(f"\n✅ Interview completed: {reason}")
                break
            
            # Generate next question
            previous_answer = self.conversation[-1]['answer']
            next_question = self.generate_next_question(previous_answer)
            
            print(f"\n❓ Question {question_number}: {next_question}")
            
            # Get answer
            answer = input("\n💬 Your answer: ").strip()
            
            if not answer:
                print("❌ Please provide an answer!")
                continue
            
            if answer.lower() in ['quit', 'exit', 'stop']:
                print("👋 Interview ended by user.")
                break
            
            # Store Q&A
            self.conversation.append({
                'question': next_question,
                'answer': answer,
                'timestamp': datetime.now()
            })
            self.questions_asked.add(next_question)
            
            # Quick feedback
            feedback = self.analyze_answer(next_question, answer)
            print(f"\n💡 Quick feedback: {feedback}")
            
            question_number += 1
        
        print(f"\n🎉 Interview completed with {len(self.conversation)} questions!")
    
    def generate_summary(self):
        """Generate interview summary"""
        print("\n📋 Generating interview summary...")
        
        conversation_text = "\n\n".join([
            f"Q: {item['question']}\nA: {item['answer']}"
            for item in self.conversation
        ])
        
        prompt = f"""
        Create a comprehensive interview summary based on this session:

        CANDIDATE: {self.resume_data.get('name', 'Candidate')}
        ROLE: {self.resume_data.get('role')}
        EXPERIENCE LEVEL: {self.resume_data.get('experience_level')}

        INTERVIEW CONVERSATION:
        {conversation_text}

        Provide a summary with:
        1. Overall impression (2-3 sentences)
        2. Key strengths demonstrated
        3. Areas that could be explored further
        4. Technical competency level
        5. Communication skills
        6. Recommendation (Strong Yes / Yes / Maybe / No)

        Keep it professional and balanced.
        """
        
        try:
            response = self.model.generate_content(prompt)
            summary = response.text.strip()
            
            print("\n" + "="*60)
            print("📊 INTERVIEW SUMMARY")
            print("="*60)
            print(summary)
            print("="*60)
            
            # Save option
            save = input("\nSave summary to file? (y/n): ").strip().lower()
            if save == 'y':
                filename = f"interview_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                with open(filename, 'w') as f:
                    f.write("INTERVIEW SUMMARY\n")
                    f.write("="*50 + "\n\n")
                    f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write(f"Candidate: {self.resume_data.get('name', 'N/A')}\n")
                    f.write(f"Role: {self.resume_data.get('role', 'N/A')}\n\n")
                    f.write("CONVERSATION:\n")
                    f.write("-" * 20 + "\n")
                    for i, item in enumerate(self.conversation, 1):
                        f.write(f"Q{i}: {item['question']}\n")
                        f.write(f"A{i}: {item['answer']}\n\n")
                    f.write("\nSUMMARY:\n")
                    f.write("-" * 20 + "\n")
                    f.write(summary)
                
                print(f"✅ Summary saved to {filename}")
                
        except Exception as e:
            print(f"❌ Summary generation failed: {e}")
    
    def run(self):
        """Main application flow"""
        try:
            # Step 1: Get resume
            resume_text = self.get_resume_text()
            
            # Step 2: Analyze resume
            if not self.analyze_resume(resume_text):
                print("❌ Failed to analyze resume. Exiting.")
                return
            
            # Step 3: Confirm start
            print(f"\n🚀 Ready to start interview for {self.resume_data.get('role', 'your role')}?")
            confirm = input("Press Enter to start (or 'quit' to exit): ").strip().lower()
            if confirm == 'quit':
                print("👋 Goodbye!")
                return
            
            # Step 4: Conduct interview
            self.conduct_interview()
            
            # Step 5: Generate summary
            if len(self.conversation) > 0:
                self.generate_summary()
            
            print("\n🎯 Thank you for using the AI Interview Assistant!")
            
        except KeyboardInterrupt:
            print("\n\n👋 Interview interrupted. Goodbye!")
        except Exception as e:
            print(f"\n❌ An error occurred: {e}")

if __name__ == "__main__":
    app = SimpleInterviewApp()
    app.run()