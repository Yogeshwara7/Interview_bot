"""
Optimized real-time voice interview WebSocket endpoint.
FIXED: Proper evaluation flow and transcript handling
"""
import asyncio
import json
import logging
import time
from typing import Dict, Any, Optional, List
from collections import deque
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

# Setup logger
logger = logging.getLogger(__name__)

# Import Google Cloud Speech conditionally
try:
    from google.cloud import speech
    SPEECH_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Google Cloud Speech not available: {e}")
    speech = None
    SPEECH_AVAILABLE = False

from ..services import question_gen
from ..db.store import interview_store
from ..services.evaluator import evaluate_answer
from ..core.google_cloud import google_clients

# Import TTS service conditionally
try:
    from ..services.text_to_speech import tts_service
    TTS_AVAILABLE = True
except Exception as e:
    logger.warning(f"TTS service not available: {e}")
    tts_service = None
    TTS_AVAILABLE = False

logger.info("🔌 Optimized realtime_voice module loaded")

router = APIRouter(prefix="/realtime", tags=["realtime"])


class OptimizedAudioBuffer:
    """Efficient audio buffer with batching and memory management."""
    
    def __init__(self, target_chunk_size: int = 4096, max_buffer_size: int = 50):
        self.buffer = bytearray()
        self.target_chunk_size = target_chunk_size
        self.queue = asyncio.Queue(maxsize=max_buffer_size)
        self.stats = {"chunks_received": 0, "bytes_received": 0, "chunks_sent": 0}
    
    async def add_chunk(self, chunk: bytes):
        """Add audio chunk with batching."""
        self.stats["chunks_received"] += 1
        self.stats["bytes_received"] += len(chunk)
        
        self.buffer.extend(chunk)
        
        # Send when buffer reaches target size
        while len(self.buffer) >= self.target_chunk_size:
            batch = bytes(self.buffer[:self.target_chunk_size])
            self.buffer = self.buffer[self.target_chunk_size:]
            
            try:
                await asyncio.wait_for(
                    self.queue.put(batch),
                    timeout=0.5
                )
                self.stats["chunks_sent"] += 1
            except asyncio.TimeoutError:
                logger.warning("Audio buffer full, dropping chunk to prevent blocking")
                break
    
    async def flush(self):
        """Flush remaining buffer."""
        if self.buffer:
            await self.queue.put(bytes(self.buffer))
            self.buffer.clear()
    
    async def get(self) -> Optional[bytes]:
        """Get next audio batch."""
        try:
            return await asyncio.wait_for(self.queue.get(), timeout=0.1)
        except asyncio.TimeoutError:
            return None
    
    def get_stats(self) -> Dict[str, int]:
        """Get buffer statistics."""
        return {**self.stats, "buffer_size": len(self.buffer)}


class OptimizedRealtimeSession:
    """Optimized real-time voice interview session."""
    
    # Configuration constants
    INTERIM_DEBOUNCE_MS = 300  # Only send interim results every 300ms
    STREAM_DURATION_LIMIT = 240  # 4 minutes (safe margin)
    MAX_ANSWER_HISTORY = 20  # Keep only recent answers in memory
    AUDIO_BATCH_SIZE = 4096  # Batch audio to reduce API calls
    
    def __init__(self, session_id: str, websocket: WebSocket):
        self.session_id = session_id
        self.websocket = websocket
        
        # Optimized audio buffer
        self.audio_buffer = OptimizedAudioBuffer(
            target_chunk_size=self.AUDIO_BATCH_SIZE,
            max_buffer_size=50
        )
        
        self.interview_state = {
            "step": 0,
            "answers": deque(maxlen=self.MAX_ANSWER_HISTORY),  # Circular buffer
            "current_question": "",
            "awaiting_answer": False  # Track if we're waiting for answer processing
        }
        
        # Stream management
        self.is_active = True
        self.stt_task = None
        self.loop = None
        
        # FIX: Better transcript management
        self.last_final_transcript = None
        self.is_processing_answer = False  # Prevent duplicate processing
        
        # Debouncing for interim results
        self.last_interim_time = 0
        self.last_interim_text = ""
        
        # Stream recycling state
        self.stream_start_time = 0
        self.current_stream_task = None
    
    async def start_interview(self):
        """Start the interview with optimized initialization."""
        try:
            logger.info(f"🎬 Starting optimized interview for session: {self.session_id}")
            
            # Capture event loop
            self.loop = asyncio.get_running_loop()
            
            # Get or create session
            session = await self._get_or_create_session()
            
            # Start STT as async task (not thread)
            logger.info("🎙️ Starting async STT task")
            self.stt_task = asyncio.create_task(self._stt_worker())
            
            # Warm up stream
            await asyncio.sleep(0.2)
            
            # Generate and send first question
            first_question = await self.generate_next_question()
            await self.send_question(first_question)
            
            # Mark that we're awaiting an answer
            self.interview_state["awaiting_answer"] = True
            
            logger.info("✅ Optimized interview started successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to start interview: {e}", exc_info=True)
            await self.send_error(f"Failed to start interview: {str(e)}")
    
    async def _get_or_create_session(self) -> Dict[str, Any]:
        """Get session from store or create in-memory session."""
        try:
            session = interview_store.get_session(self.session_id)
            if session:
                return session
        except Exception as e:
            logger.warning(f"Session lookup failed: {e}")
        
        # Create in-memory session
        return {
            "id": self.session_id,
            "job_id": "voice-interview",
            "candidate_name": "Voice Interview User",
            "role": "Software Engineer",
            "job_description": "Technical Interview",
            "history": [],
            "current_difficulty": "medium",
            "status": "active"
        }
    
    async def _stt_worker(self):
        """Async STT worker that spawns sync thread for gRPC."""
        worker_id = time.time()  # Unique ID for this worker
        logger.info(f"🎙️ Async STT worker started (ID: {worker_id:.0f})")
        
        # Run STT in thread pool since gRPC needs sync generator
        while self.is_active:
            try:
                # Check if we should still be running
                if not self.is_active:
                    logger.info(f"🛑 STT worker {worker_id:.0f} stopping (is_active=False)")
                    break
                
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    self._run_streaming_recognition_sync
                )
            except Exception as e:
                logger.error(f"❌ STT stream error (worker {worker_id:.0f}): {e}")
                if self.is_active:
                    logger.info(f"🔄 Restarting STT stream in 2 seconds (worker {worker_id:.0f})...")
                    await asyncio.sleep(2)
                else:
                    logger.info(f"🛑 Not restarting (worker {worker_id:.0f} - session inactive)")
                    break
        
        logger.info(f"🎙️ STT worker {worker_id:.0f} stopped")
    
    def _run_streaming_recognition_sync(self):
        """Synchronous streaming recognition for gRPC (runs in thread pool)."""
        if not SPEECH_AVAILABLE or not speech or not google_clients.speech_client:
            logger.error("❌ Speech recognition not available")
            return
        
        stream_id = time.time()  # Unique ID for this stream
        logger.info(f"✅ Starting sync streaming recognition (stream {stream_id:.0f})")
        
        # Configure streaming
        streaming_config = speech.StreamingRecognitionConfig(
            config=speech.RecognitionConfig(
                encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
                sample_rate_hertz=16000,
                language_code="en-US",
                enable_automatic_punctuation=True,
                use_enhanced=False,
                model="latest_short",
                max_alternatives=1,
            ),
            interim_results=True,
            single_utterance=False,  # CRITICAL: Keep stream open
        )
        
        # Create synchronous request generator
        def request_generator():
            """Synchronous generator that bridges async queue."""
            logger.info(f"🎙️ Sync request generator started (stream {stream_id:.0f})")
            chunk_count = 0
            silence_count = 0
            last_chunk_time = time.time()
            
            # Create sync-friendly queue using asyncio bridge
            while self.is_active:
                try:
                    # Check if session is still active
                    if not self.is_active:
                        logger.info(f"🛑 Request generator stopping (stream {stream_id:.0f}) - is_active=False")
                        break
                    
                    # Get chunk from async queue using concurrent.futures
                    future = asyncio.run_coroutine_threadsafe(
                        self.audio_buffer.get(),
                        self.loop
                    )
                    chunk = future.result(timeout=0.2)
                    
                    if chunk is None:
                        # Keepalive
                        silence_count += 1
                        if silence_count % 50 == 0:
                            logger.info(f"🔄 Keepalive #{silence_count} (stream {stream_id:.0f})")
                        yield speech.StreamingRecognizeRequest(audio_content=b"\x00" * 100)
                        continue
                    
                    # Real audio chunk
                    chunk_count += 1
                    last_chunk_time = time.time()
                    
                    if chunk_count % 50 == 0:
                        logger.info(f"🎙️ Sent chunk #{chunk_count} (stream {stream_id:.0f})")
                    
                    yield speech.StreamingRecognizeRequest(audio_content=chunk)
                    
                except TimeoutError:
                    # No audio available, send keepalive
                    silence_count += 1
                    
                    # Check if stream has been silent too long without any chunks
                    time_since_last_chunk = time.time() - last_chunk_time
                    if time_since_last_chunk > 10 and chunk_count > 0:
                        logger.warning(f"⚠️ No audio chunks for {time_since_last_chunk:.1f}s (stream {stream_id:.0f})")
                    
                    yield speech.StreamingRecognizeRequest(audio_content=b"\x00" * 100)
                except Exception as e:
                    logger.error(f"❌ Request generator error (stream {stream_id:.0f}): {e}")
                    break
            
            logger.info(f"🎙️ Request generator finished (stream {stream_id:.0f}): {chunk_count} chunks")
        
        try:
            # Start streaming
            self.stream_start_time = time.time()
            
            logger.info(f"🔄 Calling Google Cloud Speech streaming_recognize (stream {stream_id:.0f})...")
            responses = google_clients.speech_client.streaming_recognize(
                config=streaming_config,
                requests=request_generator(),
            )
            
            logger.info(f"✅ Streaming recognition started (stream {stream_id:.0f}), processing responses...")
            
            # Process responses (this is blocking but we're in thread pool)
            self._process_responses_sync(responses, stream_id)
            
            logger.info(f"🏁 Streaming recognition ended normally (stream {stream_id:.0f})")
            
        except Exception as e:
            logger.error(f"❌ Streaming recognition error (stream {stream_id:.0f}): {e}", exc_info=True)
            
            # Check if stream limit error
            if "invalid argument" in str(e).lower() or "400" in str(e) or "exceeded maximum" in str(e).lower():
                logger.info(f"🔄 Stream limit reached (stream {stream_id:.0f}), will restart")
                asyncio.run_coroutine_threadsafe(
                    self.send_status("Reconnecting audio stream..."),
                    self.loop
                )
            else:
                logger.error(f"⚠️ Unexpected STT error (stream {stream_id:.0f}): {e}")
                asyncio.run_coroutine_threadsafe(
                    self.send_error(f"Speech recognition error: {str(e)}"),
                    self.loop
                )
                raise
    
    def _process_responses_sync(self, responses, stream_id=0):
        """Process STT responses synchronously (runs in thread pool)."""
        response_count = 0
        last_response_time = time.time()
        no_results_count = 0
        
        logger.info(f"🎧 Starting to process STT responses (stream {stream_id:.0f})...")
        
        try:
            for response in responses:
                # Check if session is still active
                if not self.is_active:
                    logger.info(f"⏹️ Session no longer active, stopping response processing (stream {stream_id:.0f})")
                    break
                
                # Track response timing
                current_time = time.time()
                time_since_last = current_time - last_response_time
                last_response_time = current_time
                
                # Check stream duration for proactive recycling
                stream_duration = current_time - self.stream_start_time
                if stream_duration > self.STREAM_DURATION_LIMIT:
                    logger.info(f"🔄 Stream duration limit reached ({stream_duration:.1f}s), recycling (stream {stream_id:.0f})")
                    break
                
                response_count += 1
                
                if response_count % 20 == 0:
                    logger.info(f"📊 Processed {response_count} responses (stream {stream_id:.0f}, last {time_since_last:.2f}s ago)")
                
                if not response.results:
                    no_results_count += 1
                    if no_results_count % 100 == 0:
                        logger.warning(f"⚠️ Received {no_results_count} empty responses (stream {stream_id:.0f})")
                    continue
                
                # Reset no-results counter on valid result
                no_results_count = 0
                
                for result in response.results:
                    if not result.alternatives:
                        continue
                    
                    transcript = result.alternatives[0].transcript
                    confidence = getattr(result.alternatives[0], 'confidence', 0.0)
                    is_final = result.is_final
                    
                    # Log with more context
                    logger.info(f"🎤 Transcript (Q{self.interview_state['step']}, stream {stream_id:.0f}): '{transcript[:50]}...' (final={is_final})")
                    
                    # FIX: Only skip during evaluation, not during processing
                    # Allow transcripts to continue flowing for next question
                    if self.is_processing_answer and self.interview_state["awaiting_answer"]:
                        # Only skip if we're still waiting for evaluation of CURRENT answer
                        logger.debug(f"⏸️ Skipping transcript (evaluating current answer)")
                        continue
                    
                    # Debounce interim results
                    if not is_final:
                        current_time = time.time()
                        time_since_last_interim = (current_time - self.last_interim_time) * 1000
                        
                        if (time_since_last_interim < self.INTERIM_DEBOUNCE_MS and 
                            transcript == self.last_interim_text):
                            continue
                        
                        self.last_interim_time = current_time
                        self.last_interim_text = transcript
                    
                    # Send to frontend (thread-safe)
                    asyncio.run_coroutine_threadsafe(
                        self.send_transcript(transcript, is_final, confidence),
                        self.loop
                    )
                    
                    # Store final transcript and trigger auto-processing
                    if is_final and transcript.strip():
                        self.last_final_transcript = transcript
                        logger.info(f"✅ Final transcript stored (Q{self.interview_state['step']}, stream {stream_id:.0f}): '{transcript}'")
                        
                        # Only trigger auto-processing if we're actually waiting for an answer
                        if self.interview_state["awaiting_answer"] and not self.is_processing_answer:
                            logger.info(f"🎯 Triggering auto-process task (stream {stream_id:.0f})")
                            asyncio.run_coroutine_threadsafe(
                                self._auto_process_answer_with_delay(),
                                self.loop
                            )
                        else:
                            logger.info(f"⚠️ Not triggering auto-process (stream {stream_id:.0f}): awaiting={self.interview_state['awaiting_answer']}, processing={self.is_processing_answer}")
            
            logger.info(f"🏁 Response processing loop ended (stream {stream_id:.0f}): {response_count} responses processed")
            
        except Exception as e:
            logger.error(f"❌ Error in response processing loop (stream {stream_id:.0f}): {e}", exc_info=True)
            raise
    
    async def _auto_process_answer_with_delay(self):
        """Automatically process answer after detecting end of speech."""
        # Store the transcript that triggered this
        transcript_to_process = self.last_final_transcript
        
        # Wait for potential continuation
        await asyncio.sleep(1.5)
        
        # Check if transcript is still the same (no new speech)
        if (transcript_to_process == self.last_final_transcript and 
            not self.is_processing_answer and 
            self.interview_state["awaiting_answer"]):
            
            logger.info(f"⏰ Auto-processing answer after silence: '{transcript_to_process}'")
            
            # Important: Clear the transcript BEFORE processing to allow new transcripts
            self.last_final_transcript = None
            
            await self.process_answer(transcript_to_process)
    
    async def process_answer(self, answer: str):
        """Process answer with async evaluation."""
        # FIX: Prevent duplicate processing
        if self.is_processing_answer:
            logger.warning(f"⚠️ Already processing an answer, ignoring duplicate request")
            return
        
        if not self.interview_state["awaiting_answer"]:
            logger.warning(f"⚠️ Not awaiting answer, ignoring: '{answer[:30]}...'")
            return
        
        try:
            logger.info(f"📝 ========== STARTING ANSWER PROCESSING ==========")
            logger.info(f"Answer: '{answer}'")
            logger.info(f"Step: {self.interview_state['step']}")
            
            self.is_processing_answer = True
            self.interview_state["awaiting_answer"] = False
            
            # Store answer in circular buffer
            self.interview_state["answers"].append({
                "question": self.interview_state["current_question"],
                "answer": answer,
                "timestamp": time.time()
            })
            
            await self.send_status(f"Evaluating your answer...")
            
            # FIX: Async evaluation with proper error handling
            try:
                interview_data = interview_store.get_session(self.session_id)
                role = interview_data.get("role", "Software Developer") if interview_data else "Software Developer"
                
                logger.info(f"🤖 Starting evaluation for: '{answer[:50]}...'")
                
                # Run evaluation without blocking
                evaluation_result = await asyncio.wait_for(
                    asyncio.get_event_loop().run_in_executor(
                        None,
                        evaluate_answer,
                        role,
                        self.interview_state["current_question"],
                        answer
                    ),
                    timeout=20.0  # 20 second timeout for evaluation
                )
                
                logger.info(f"✅ Evaluation complete: Score {evaluation_result.score}/10")
                
                # Send evaluation feedback
                await self.send_evaluation({
                    "feedback": evaluation_result.feedback,
                    "score": evaluation_result.score,
                    "strengths": getattr(evaluation_result, "strengths", []),
                    "weaknesses": getattr(evaluation_result, "weaknesses", [])
                })
                
                # Store evaluation
                self.interview_state["answers"][-1]["evaluation"] = {
                    "score": evaluation_result.score,
                    "feedback": evaluation_result.feedback,
                    "strengths": evaluation_result.strengths,
                    "weaknesses": evaluation_result.weaknesses
                }
                
            except asyncio.TimeoutError:
                logger.warning("⏱️ Evaluation timed out, using default feedback")
                await self.send_evaluation({
                    "feedback": "Thank you for your answer. Let's continue with the next question.",
                    "score": 5
                })
            except Exception as eval_error:
                logger.warning(f"Evaluation failed: {eval_error}")
                await self.send_evaluation({
                    "feedback": "Thank you for your answer. Let's continue.",
                    "score": 5
                })
            
            # Small delay before next question
            await asyncio.sleep(1.0)
            
            logger.info(f"📝 ========== ANSWER PROCESSING COMPLETE ==========")
            logger.info(f"📝 Processing flag will be cleared")
            logger.info(f"📝 Now generating next question...")
            
            # CRITICAL: Clear processing flag BEFORE generating next question
            self.is_processing_answer = False
            
            # CRITICAL FIX: Restart STT stream after each answer
            # Google Speech API sometimes stops processing after final results
            logger.info("🔄 Restarting STT stream for next question...")
            await self._restart_stt_stream()
            
            # Generate next question
            logger.info("❓ Generating next question...")
            next_question = await self.generate_next_question()
            
            if next_question:
                await self.send_question(next_question)
                # Mark that we're awaiting the next answer
                self.interview_state["awaiting_answer"] = True
                logger.info(f"✅ Ready for next answer - awaiting_answer=True, is_processing=False")
            else:
                await self.send_completion()
            
        except Exception as e:
            logger.error(f"Error processing answer: {e}", exc_info=True)
            await self.send_error(f"Failed to process answer: {str(e)}")
            # Make sure to clear flags even on error
            self.is_processing_answer = False
            self.interview_state["awaiting_answer"] = False
    
    async def _restart_stt_stream(self):
        """Restart the STT stream to ensure fresh recognition."""
        try:
            logger.info("🔄 Stopping current STT stream...")
            
            # Set flag to stop current stream processing
            old_is_active = self.is_active
            self.is_active = False
            
            # Cancel current STT task
            if self.stt_task and not self.stt_task.done():
                self.stt_task.cancel()
                try:
                    await asyncio.wait_for(self.stt_task, timeout=3.0)
                except (asyncio.CancelledError, asyncio.TimeoutError):
                    logger.warning("⚠️ STT task cancellation timed out")
                    pass
            
            # Wait for cleanup
            await asyncio.sleep(0.5)
            
            # Re-enable stream
            self.is_active = True
            
            # Clear any stale state
            self.last_final_transcript = None
            self.last_interim_text = ""
            
            # Restart STT task
            logger.info("✅ Starting new STT stream...")
            self.stt_task = asyncio.create_task(self._stt_worker())
            
            # Give it time to initialize
            await asyncio.sleep(0.5)
            
            logger.info("✅ STT stream restarted successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to restart STT stream: {e}", exc_info=True)
            # Make sure we're still active
            self.is_active = True
    
    async def generate_next_question(self) -> Optional[str]:
        """Generate next question with timeout protection."""
        try:
            logger.info(f"Generating question for step: {self.interview_state['step']}")
            
            # Check if we've reached the 10 question limit
            # Count actual questions asked (answers with questions)
            current_step = self.interview_state["step"]
            total_answers = len(self.interview_state["answers"])
            
            logger.info(f"🔢 Question generation check: step={current_step}, total_answers={total_answers}")
            
            # If we already have 10 answers, we've asked 10 questions - stop here
            if total_answers >= 10:
                logger.info(f"🏁 Reached 10 question limit (answered {total_answers} questions), ending interview")
                return None
            
            interview_data = interview_store.get_session(self.session_id)
            if not interview_data:
                logger.error("Interview not found")
                return None
            
            # Prepare parameters
            role = interview_data.get("role", "Software Developer")
            history = list(self.interview_state["answers"])  # Convert deque to list
            job_description = interview_data.get("job_description", "")
            
            try:
                # Generate with timeout
                question_text = await asyncio.wait_for(
                    asyncio.get_event_loop().run_in_executor(
                        None,
                        question_gen.generate_question,
                        role,
                        history,
                        "medium",
                        job_description
                    ),
                    timeout=15.0  # 15 second timeout
                )
                
                if question_text:
                    self.interview_state["step"] += 1
                    logger.info(f"📈 Step incremented to: {self.interview_state['step']}")
                    self.interview_state["current_question"] = question_text
                    return question_text
                    
            except asyncio.TimeoutError:
                logger.warning("⏱️ Question generation timed out, using fallback")
                return self._get_fallback_question()
                
        except Exception as e:
            logger.error(f"Error generating question: {e}")
            return self._get_fallback_question()
    
    def _get_fallback_question(self) -> str:
        """Get fallback question when generation fails."""
        fallback_questions = [
            "Hello! Welcome to your technical interview. Tell me about yourself and your experience.",
            "Can you explain the difference between var, let, and const in JavaScript?",
            "How would you explain closures in JavaScript?",
            "What is the purpose of the useEffect hook in React?",
            "How would you design a simple URL shortener?",
            "Tell me about a challenging technical problem you've solved recently."
        ]
        step = min(self.interview_state["step"], len(fallback_questions) - 1)
        question = fallback_questions[step]
        self.interview_state["step"] += 1
        logger.info(f"📈 Fallback step incremented to: {self.interview_state['step']}")
        self.interview_state["current_question"] = question
        return question
    
    async def send_question(self, question: str):
        """Send question with background TTS generation."""
        try:
            # Send question text immediately
            await self.websocket.send_text(json.dumps({
                "event": "question",
                "text": question,
                "step": self.interview_state["step"]
            }))
            
            logger.info(f"✅ Sent question #{self.interview_state['step']}: {question[:50]}...")
            
            # Generate TTS in background (non-blocking)
            if TTS_AVAILABLE and tts_service:
                asyncio.create_task(self._send_tts(question))
            
        except Exception as e:
            logger.error(f"Error sending question: {e}")
    
    async def _send_tts(self, text: str):
        """Generate and send TTS audio in background."""
        try:
            audio_response = await tts_service.synthesize_speech(text)
            await self.websocket.send_bytes(audio_response.audio_data)
            logger.info(f"✅ TTS audio sent ({len(audio_response.audio_data)} bytes)")
        except Exception as e:
            logger.warning(f"TTS synthesis failed: {e}")
    
    async def send_transcript(self, text: str, is_final: bool, confidence: float):
        """Send transcript update."""
        try:
            await self.websocket.send_text(json.dumps({
                "event": "transcript",
                "text": text,
                "is_final": is_final,
                "confidence": confidence
            }))
        except Exception as e:
            logger.error(f"Error sending transcript: {e}")
    
    async def send_status(self, status: str):
        """Send status message."""
        try:
            await self.websocket.send_text(json.dumps({
                "event": "status",
                "message": status
            }))
            logger.info(f"📤 Status: {status}")
        except Exception as e:
            logger.error(f"Error sending status: {e}")
    
    async def send_evaluation(self, evaluation: Dict[str, Any]):
        """Send evaluation feedback."""
        try:
            message = {
                "event": "evaluation",
                "feedback": evaluation.get("feedback", ""),
                "score": evaluation.get("score", 0),
                "strengths": evaluation.get("strengths", []),
                "weaknesses": evaluation.get("weaknesses", [])
            }
            await self.websocket.send_text(json.dumps(message))
            logger.info(f"📤 Evaluation sent: Score {evaluation.get('score')}/10")
        except Exception as e:
            logger.error(f"Error sending evaluation: {e}")
    
    async def send_completion(self):
        """Send interview completion."""
        try:
            total_answers = len(self.interview_state["answers"])
            
            # Calculate total score
            total_score = 0
            scored_answers = 0
            for answer in self.interview_state["answers"]:
                if answer.get("evaluation") and answer["evaluation"].get("score"):
                    total_score += answer["evaluation"]["score"]
                    scored_answers += 1
            
            average_score = round(total_score / scored_answers, 1) if scored_answers > 0 else 0
            
            completion_message = f"Interview completed! You answered {total_answers} questions with an average score of {average_score}/10. Thank you for your time!"
            
            await self.websocket.send_text(json.dumps({
                "event": "completion",
                "message": completion_message,
                "total_questions": total_answers,
                "average_score": average_score,
                "total_score": total_score
            }))
            
            if TTS_AVAILABLE and tts_service:
                asyncio.create_task(self._send_tts(completion_message))
            
            # Save session data to store
            try:
                # Convert answers to the format expected by the result page
                questions_and_answers = []
                for i, answer in enumerate(self.interview_state["answers"]):
                    if answer.get("evaluation"):
                        eval_data = answer["evaluation"]
                        questions_and_answers.append({
                            "question": answer["question"],
                            "answer": answer["answer"],
                            "score": eval_data["score"] if isinstance(eval_data, dict) else eval_data.score,
                            "feedback": eval_data["feedback"] if isinstance(eval_data, dict) else eval_data.feedback,
                            "strengths": eval_data.get("strengths", "Good response") if isinstance(eval_data, dict) else getattr(eval_data, "strengths", "Good response"),
                            "weaknesses": eval_data.get("weaknesses", "Could be improved") if isinstance(eval_data, dict) else getattr(eval_data, "weaknesses", "Could be improved")
                        })
                
                # Update session with final results
                interview_store.update_session(self.session_id, {
                    "status": "completed",
                    "history": questions_and_answers,
                    "overall_score": average_score,
                    "total_questions": total_answers
                })
                
                logger.info(f"💾 Session data saved for {self.session_id}")
                
            except Exception as save_error:
                logger.error(f"Failed to save session data: {save_error}")
            
            logger.info(f"🏁 Interview completed: {total_answers} questions answered, average score: {average_score}/10")
            
        except Exception as e:
            logger.error(f"Error sending completion: {e}")
    
    async def send_error(self, message: str):
        """Send error message."""
        try:
            await self.websocket.send_text(json.dumps({
                "event": "error",
                "message": message
            }))
        except Exception as e:
            logger.error(f"Error sending error: {e}")
    
    async def add_audio_chunk(self, chunk: bytes):
        """Add audio chunk to optimized buffer."""
        if not self.is_active:
            logger.warning("Session not active, ignoring audio chunk")
            return
        
        # FIX: Continue accepting audio even during processing
        # This ensures continuous transcription
        try:
            await self.audio_buffer.add_chunk(chunk)
        except Exception as e:
            logger.error(f"Failed to queue audio: {e}")
    
    async def stop(self):
        """Stop session and cleanup."""
        self.is_active = False
        
        # Cancel STT task
        if self.stt_task and not self.stt_task.done():
            self.stt_task.cancel()
            try:
                await self.stt_task
            except asyncio.CancelledError:
                pass
        
        # Flush audio buffer
        await self.audio_buffer.flush()
        
        logger.info(f"Session {self.session_id} stopped cleanly")


# Active sessions
active_sessions: Dict[str, OptimizedRealtimeSession] = {}


@router.get("/test-http")
async def test_http():
    """HTTP test endpoint."""
    return {
        "message": "Optimized HTTP endpoint working",
        "status": "ready",
        "optimizations": [
            "AsyncIO-native queues",
            "Audio chunk batching",
            "Debounced interim results",
            "Memory-efficient buffers",
            "Seamless stream recycling",
            "Auto-answer processing"
        ]
    }


@router.websocket("/voice-interview/{session_id}")
async def optimized_voice_interview(websocket: WebSocket, session_id: str):
    """Optimized WebSocket endpoint for voice interviews."""
    logger.info(f"🚀 Optimized WebSocket handler called for: {session_id}")
    
    session = None
    try:
        await websocket.accept()
        logger.info(f"🔌 WebSocket connected: {session_id}")
        
        # Create optimized session
        session = OptimizedRealtimeSession(session_id, websocket)
        active_sessions[session_id] = session
        
        # Start interview
        await session.start_interview()
        
        # Message receive loop
        chunk_count = 0
        while True:
            try:
                message = await websocket.receive()
                
                if message["type"] == "websocket.receive":
                    if "bytes" in message:
                        # Audio chunk - always accept
                        chunk_count += 1
                        if chunk_count % 20 == 0:
                            logger.info(f"🎤 Received {chunk_count} audio chunks")
                        
                        await session.add_audio_chunk(message["bytes"])
                        
                    elif "text" in message:
                        # JSON command
                        try:
                            data = json.loads(message["text"])
                            command = data.get("command")
                            
                            logger.info(f"📨 Received command: {command}")
                            
                            # FIX: Manual trigger still available but not required
                            if command == "final_answer":
                                if session.last_final_transcript and not session.is_processing_answer:
                                    logger.info("🎯 Manual final_answer trigger")
                                    await session.process_answer(session.last_final_transcript)
                                    
                            elif command == "stop_interview":
                                await session.send_completion()
                                break
                                
                        except json.JSONDecodeError:
                            logger.warning("Invalid JSON command")
                
            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected: {session_id}")
                break
            except Exception as e:
                logger.error(f"Error receiving message: {e}")
                await asyncio.sleep(0.1)
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error for {session_id}: {e}", exc_info=True)
    finally:
        # Cleanup
        if session:
            await session.stop()
        if session_id in active_sessions:
            del active_sessions[session_id]
        logger.info(f"Session {session_id} cleaned up")


@router.get("/active-sessions")
async def get_active_sessions():
    """Get active sessions with stats."""
    sessions_info = {}
    for sid, session in active_sessions.items():
        sessions_info[sid] = {
            "step": session.interview_state["step"],
            "answers_count": len(session.interview_state["answers"]),
            "buffer_stats": session.audio_buffer.get_stats(),
            "awaiting_answer": session.interview_state["awaiting_answer"],
            "is_processing": session.is_processing_answer
        }
    
    return {
        "active_sessions": list(active_sessions.keys()),
        "count": len(active_sessions),
        "details": sessions_info
    }