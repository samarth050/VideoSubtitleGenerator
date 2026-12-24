import tkinter as tk
import time
import threading
import os
from utils.logger import AppLogger
from services.subtitle_workflow import SubtitleWorkflow
from tkinter import ttk
from tkinter import filedialog
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText
from services.language_detection import format_language


class GenerateTab(tk.Frame):

    def __init__(self, parent):

        super().__init__(parent)

        # ---------------------------------
        # Data
        # ---------------------------------

        self.workflow = SubtitleWorkflow()
        #
        # Logger
        #

        self.logger = AppLogger.get_logger()
        # ---------------------------------
        # Tk Variables
        # ---------------------------------

        self.video_path = tk.StringVar()

        self.selected_model = tk.StringVar(
            value="small"
        )

        # ---------------------------------
        # Runtime Variables
        # ---------------------------------

        
        self.start_time: float | None = None
        self.generated_srt = None
        self.on_srt_created = None
        #
        # Cancellation
        #

        self.cancel_requested = False        
        # ---------------------------------
        # Build User Interface
        # ---------------------------------

        self.build_ui()

    def build_ui(self):
        style = ttk.Style(self)
        style.configure("GenerateTitle.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("GenerateSubtitle.TLabel", foreground="#596579")
        style.configure("GenerateSection.TLabelframe", padding=(12, 10))
        style.configure("GenerateSection.TLabelframe.Label", font=("Segoe UI", 10, "bold"))
        style.configure("GenerateStatus.TLabel", font=("Segoe UI", 10, "bold"))

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        content = ttk.Frame(self, padding=(22, 18, 22, 18))
        content.grid(row=0, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(5, weight=1)

        ttk.Label(content, text="Generate English Subtitles", style="GenerateTitle.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            content,
            text="Choose a video and transcription model to create an editable subtitle file.",
            style="GenerateSubtitle.TLabel"
        ).grid(row=1, column=0, sticky="w", pady=(3, 14))

        setup = ttk.LabelFrame(content, text="Transcription setup", style="GenerateSection.TLabelframe")
        setup.grid(row=2, column=0, sticky="ew")
        setup.columnconfigure(1, weight=1)
        ttk.Label(setup, text="Video file").grid(row=0, column=0, sticky="w", padx=(0, 12), pady=5)
        self.video_entry = ttk.Entry(setup, textvariable=self.video_path)
        self.video_entry.grid(row=0, column=1, sticky="ew", pady=5)
        ttk.Button(setup, text="Browse…", command=self.browse).grid(row=0, column=2, padx=(8, 0), pady=5)
        self.file_label = ttk.Label(setup, text="No video selected", style="GenerateSubtitle.TLabel")
        self.file_label.grid(row=1, column=1, columnspan=2, sticky="w", pady=(0, 5))

        ttk.Label(setup, text="Whisper model").grid(row=2, column=0, sticky="w", padx=(0, 12), pady=5)
        self.model_combo = ttk.Combobox(
            setup, textvariable=self.selected_model,
            values=("tiny", "base", "small", "medium", "large-v3"),
            state="readonly", width=16
        )
        self.model_combo.grid(row=2, column=1, sticky="w", pady=5)
        self.model_info_label = ttk.Label(setup, text="Recommended", style="GenerateSubtitle.TLabel")
        self.model_info_label.grid(row=3, column=1, columnspan=2, sticky="w", pady=(0, 4))
        self.selected_model.trace_add("write", self.on_model_change)

        activity = ttk.Frame(content, padding=(0, 12, 0, 8))
        activity.grid(row=3, column=0, sticky="ew")
        activity.columnconfigure(0, weight=1)
        actions = ttk.Frame(activity)
        actions.grid(row=0, column=0, sticky="w")
        self.generate_btn = ttk.Button(
            actions, text="Generate subtitles", command=self.start_transcription, style="Accent.TButton"
        )
        self.generate_btn.pack(side=tk.LEFT, padx=(0, 8))
        self.cancel_btn = ttk.Button(actions, text="Cancel", command=self.cancel_transcription, state="disabled")
        self.cancel_btn.pack(side=tk.LEFT, padx=(0, 8))
        self.reset_btn = ttk.Button(actions, text="Reset", command=self.reset_gui)
        self.reset_btn.pack(side=tk.LEFT)
        self.status_label = ttk.Label(activity, text="Ready", style="GenerateStatus.TLabel")
        self.status_label.grid(row=0, column=1, sticky="e")
        self.progress_bar = ttk.Progressbar(activity, mode="determinate", maximum=100)
        self.progress_bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 5))
        details = ttk.Frame(activity)
        details.grid(row=2, column=0, columnspan=2, sticky="ew")
        details.columnconfigure(0, weight=1)
        self.language_label = ttk.Label(details, text="Detected language: Unknown")
        self.language_label.grid(row=0, column=0, sticky="w")
        self.time_label = ttk.Label(details, text="Elapsed: 00:00   Remaining: --:--")
        self.time_label.grid(row=0, column=1, sticky="e")

        validation = ttk.LabelFrame(content, text="Validation details", style="GenerateSection.TLabelframe")
        validation.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        validation.columnconfigure(0, weight=1)
        self.validation_label = ttk.Label(validation, text="Select a video to begin.", justify="left", wraplength=980)
        self.validation_label.grid(row=0, column=0, sticky="ew")

        preview_frame = ttk.LabelFrame(content, text="Transcript preview", style="GenerateSection.TLabelframe")
        preview_frame.grid(row=5, column=0, sticky="nsew")
        preview_frame.columnconfigure(0, weight=1)
        preview_frame.rowconfigure(0, weight=1)
        self.preview = ScrolledText(
            preview_frame, wrap="word", height=12, font=("Segoe UI", 10),
            padx=10, pady=8, relief="flat", borderwidth=0
        )
        self.preview.grid(row=0, column=0, sticky="nsew")

    def browse(self):

        file = filedialog.askopenfilename(
            filetypes=[
                (
                    "Video Files",
                    "*.mp4 *.mkv *.avi *.mov *.wmv"
                )
            ]
        )

        if file:

            self.video_path.set(file)

            self.file_label.config(text=os.path.basename(file))

    def update_progress(self, percent):

        self.after(
            0,
            lambda: self.progress_bar.configure(
                value=percent
            )
        )

    def update_status(self, text):

        self.after(
            0,
            lambda:
            self.status_label.config(
                text=text
            )
        )
        
    def update_validation(self, text):

        self.after(
            0,
            lambda:
            self.validation_label.config(
                text=text
            )
        )

    def update_language(self, language):

        self.after(
            0,
            lambda:
            self.language_label.config(
                text=
                f"Detected Language: {format_language(language)}"
            )
        )

    def clear_preview(self):

        self.after(
            0,
            lambda:
            self.preview.delete(
                "1.0",
                tk.END
            )
        )

    def add_preview_text(self, text):

        self.after(
            0,
            lambda:
            self.preview.insert(
                tk.END,
                text + "\n"
            )
        )

    def update_time(
            self,
            percent):
        if self.start_time is None:
            return

        if percent <= 0:
            return

        elapsed = time.time() - self.start_time

        remaining = (
            elapsed / percent
        ) * (100 - percent)

        elapsed_minutes = int(elapsed // 60)
        elapsed_seconds = int(elapsed % 60)

        remaining_minutes = int(remaining // 60)
        remaining_seconds = int(remaining % 60)

        self.after(
            0,
            lambda:
            self.time_label.config(
                text=
                f"Elapsed: "
                f"{elapsed_minutes:02}:{elapsed_seconds:02}    "
                f"Remaining: "
                f"{remaining_minutes:02}:{remaining_seconds:02}"
            )
        )

    # ----------------------------------
    # Status
    # ----------------------------------

    def on_model_change(self, *args):

        descriptions = {
            "tiny": "Fastest, lowest accuracy",
            "base": "Fast, good quality",
            "small": "Recommended",
            "medium": "High quality",
            "large-v3": "Best quality, slowest"
        }

        self.model_info_label.config(
            text=descriptions.get(
                self.selected_model.get(),
                ""
            )
        )

    def reset_gui(self):

        self.video_path.set("")

        self.file_label.config(
            text="No file selected"
        )

        self.preview.delete(
            "1.0",
            tk.END
        )

        self.status_label.config(
            text="Ready"
        )

        self.validation_label.config(
            text=""
        )

        self.language_label.config(
            text="Detected Language: Unknown"
        )

        self.progress_bar["value"] = 0

        self.time_label.config(
            text="Elapsed: 00:00   Remaining: --:--"
        )

        self.selected_model.set("small")

        self.generate_btn.config(
            state="normal"
        )

    def cancel_transcription(self):

        self.cancel_requested = True

        self.cancel_btn.config(
            state="disabled"
        )

        self.update_status(
            "Cancelling..."
        )

    def start_transcription(self):

        if not self.video_path.get():

            messagebox.showerror(
                "Error",
                "Please select a video file."
            )

            return

        self.preview.delete(
            "1.0",
            tk.END
        )
        self.logger.info("------------------------------------------")
        self.logger.info("New transcription started")
        self.logger.info(
            "Video : %s",
            self.video_path.get()
        )
        self.logger.info("Working directory: %s", os.getcwd())
        self.logger.info(
            "Model : %s",
            self.selected_model.get()
        )
        self.generate_btn.config(
            state="disabled"
        )

        self.cancel_requested = False

        self.cancel_btn.config(
            state="normal"
        )

        thread = threading.Thread(
            target=self.transcribe_video,
            daemon=True
        )
        thread.start()

    # ----------------------------------
    # Actual Processing
    # ----------------------------------

    def transcribe_video(self):

        try:

            self.update_status(
                "Validating Video..."
            )

            result = self.workflow.validate(
                self.video_path.get(),
                self.selected_model.get(),
                self.logger
            )
            self.logger.info(
                "Validation completed"
            )

            self.logger.info(
                "Validation Result : %s",
                result.message
            )
            validation_text = (
                f"Model: "
                f"{self.selected_model.get().upper()}\n"
                f"{result.message}\n"
                f"File Size: "
                f"{result.size_gb:.2f} GB\n"
                f"Duration: "
                f"{self.workflow.format_duration(result.duration)}\n"
                f"Estimated Processing Time: "
                f"{result.estimate_low}-{result.estimate_high} minutes"
            )

            self.update_validation(
                validation_text
            )

            if not result.valid:

                self.after(
                    0,
                    lambda:
                    messagebox.showerror(
                        "Video Validation Error",
                        result.message
                    )
                )
                self.logger.error(
                    "Validation failed"
                )

                self.logger.error(
                    result.message
                )
                return

            #print(message)            
            
            self.update_status(
                "Loading Model..."
            )
            self.logger.info(
                "Loading Whisper model..."
            )        

            self.update_status(
                "Detecting language..."
            )

            self.start_time = time.time()

            try:
                detected_language = self.workflow.detect_language(
                    self.video_path.get(),
                    self.selected_model.get(),
                    duration=result.duration,
                    language_callback=self.update_language,
                )
            except Exception as ex:
                detected_language = None
                self.logger.warning(
                    "Language detection failed; continuing with transcription: %s",
                    ex,
                )
                self.update_language(None)

            self.update_status("Transcribing...")
            segments_generator, info = self.workflow.transcribe(
                self.video_path.get(),
                self.selected_model.get(),
            )
            self.logger.info(
                "Whisper model loaded"
            )

            self.logger.info(
                "Transcription started"
            )
            segments = []
            #print("Segments type:", type(segments))
            #print("Segments count:", len(segments))

            self.update_language(detected_language)
            self.logger.info(
                "Detected language : %s",
                detected_language or "unknown"
            )
            self.clear_preview()
            self.update_progress(0)
            for segment in segments_generator:

                #
                # User pressed Cancel
                #

                if self.cancel_requested:

                    self.update_status(
                        "Cancelled"
                    )

                    #
                    # Ask whether to save the work completed so far.
                    #

                    if len(segments) >= 5:

                        save_partial = messagebox.askyesno(

                            "Cancelled",

                            "Subtitle generation was cancelled.\n\n"
                            "Do you want to save the subtitles generated so far?"

                        )

                        if save_partial:

                            video_file = self.video_path.get()

                            srt_file = self.workflow.save(

                                video_file,

                                segments

                            )

                            self.generated_srt = srt_file

                            self.after(

                                0,

                                lambda:

                                messagebox.showinfo(

                                    "Partial Subtitle Saved",

                                    f"Partial subtitle saved:\n\n{srt_file}"

                                )

                            )
                            self.logger.info(
                                "Partial subtitle saved : %s",
                                srt_file
                            )
                    else:

                        self.after(

                            0,

                            lambda:

                            messagebox.showinfo(

                                "Cancelled",

                                "Subtitle generation cancelled."

                            )

                        )
                    self.logger.warning(
                        "Transcription cancelled by user"
                    )
                    return

                segments.append(segment)

                percent = (
                    segment.end / result.duration
                ) * 100

                self.update_progress(percent)

                self.update_time(percent)

                self.update_status(
                    f"Transcribing... {percent:.1f}%"
                )

                self.add_preview_text(
                    segment.text.strip()
                )
            if self.cancel_requested:

                return
            self.update_progress(100)

            video_file = self.video_path.get()

            srt_file = self.workflow.save(
                video_file,
                segments
            )

            self.generated_srt = srt_file

            # Notify MainWindow that both video and subtitle are ready
            if self.on_srt_created:

                callback = self.on_srt_created

                if callback is not None:

                    self.after(
                        0,
                        lambda: callback(
                            video_file,
                            srt_file
                        )
                    )
            self.logger.info(
                "Transcription completed successfully"
            )

            self.logger.info(
                "Subtitle count : %d",
                len(segments)
            )

            self.logger.info(
                "Subtitle saved : %s",
                srt_file
            )
            self.update_status(
                "Completed"
            )

            total_time = time.time() - self.start_time

            minutes = int(total_time // 60)
            seconds = int(total_time % 60)

            self.after(
                0,
                lambda:
                self.time_label.config(
                    text=f"Completed in {minutes:02}:{seconds:02}"
                )
            )

            self.after(
                0,
                lambda:
                messagebox.showinfo(
                    "Subtitle Saved",
                    f"SRT File Created:\n\n{srt_file}"
                )
            )

        except Exception as ex:
            self.logger.exception(
                "Unhandled exception during transcription"
            )
            self.after(
                0,
                lambda error=ex:
                messagebox.showerror(
                    "Error",
                    str(error)
                )
            )

            self.update_status(
                "Failed"
            )

        finally:

            def finish():

                self.generate_btn.config(
                    state="normal"
                )

                self.cancel_btn.config(
                    state="disabled"
                )

            self.after(
                0,
                finish
            )
