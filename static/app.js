var nos;
var curr = 0;
var data = {};
const NOT_MARKED=0;
const MARKED=1;
const BOOKMARKED=2;
const MARKED_BOOKMARKED=3;
const SUBMITTED = 4;
const SUBMITTED_BOOKMARKED = 5;

function mySnackBar() {
    var x = document.getElementById("snackbar");
    x.className = "show";
    setTimeout(function(){ x.className = x.className.replace("show", ""); }, 10000);
  }

window.onfocus = function(event) {
    mySnackBar();
    $.ajax({
                  data : {'testid': tid},
                  type: "POST",
                  url: "/window_event"   
                });
};

window.onblur = function(event) {
    mySnackBar();
    $.ajax({
                  data : {'testid': tid},
                  type: "POST",
                  url: "/window_event"   
                });
};

  var stream = document.getElementById("stream");
  var capture = document.getElementById("capture");
  var cameraStream = null;
  var cameraRetryCount = 0;
  var maxCameraRetries = 3;
      
  var array = null;
  var values = 0;
  var length = null;
  
  // MediaPipe Proctoring
  var mediaPipeProctor = null;
  var faceDetectionResult = null;
  var mediaPipeInitialized = false;

  function showCameraError(message) {
    // Show user-friendly error message
    var errorDiv = document.createElement('div');
    errorDiv.className = 'alert alert-danger mt-3';
    errorDiv.innerHTML = '<strong>Camera Error:</strong> ' + message + 
      '<button class="btn btn-sm btn-primary ml-2" onclick="retryCamera()">Retry</button>';
    
    var container = document.getElementById('videocheck');
    if (container) {
      container.innerHTML = '';
      container.appendChild(errorDiv);
    }
    console.error('[Camera] ' + message);
  }

  function retryCamera() {
    if (cameraRetryCount < maxCameraRetries) {
      cameraRetryCount++;
      console.log('[Camera] Retry attempt ' + cameraRetryCount + '/' + maxCameraRetries);
      startStreaming();
    } else {
      showCameraError('Maximum retry attempts reached. Please refresh the page and ensure camera permissions are granted.');
    }
  }

  async function enumerateCameras() {
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const videoDevices = devices.filter(device => device.kind === 'videoinput');
      console.log('[Camera] Available cameras:', videoDevices.length);
      videoDevices.forEach((device, index) => {
        console.log(`[Camera] ${index + 1}. ${device.label || 'Camera ' + (index + 1)}`);
      });
      
      // Try to find built-in/laptop camera first
      const builtinKeywords = ['integrated', 'built-in', 'internal', 'webcam', 'laptop'];
      let preferredDevice = null;
      
      for (const device of videoDevices) {
        const label = device.label.toLowerCase();
        if (builtinKeywords.some(keyword => label.includes(keyword))) {
          preferredDevice = device;
          console.log('[Camera] Found built-in camera:', device.label);
          break;
        }
      }
      
      return { all: videoDevices, preferred: preferredDevice };
    } catch (err) {
      console.error('[Camera] Error enumerating devices:', err);
      return { all: [], preferred: null };
    }
  }

  function startStreaming() {
    var mediaSupport = 'mediaDevices' in navigator;
    
    if (!mediaSupport) {
      showCameraError('Your browser does not support camera access. Please use a modern browser like Chrome, Firefox, or Edge.');
      return;
    }

    // Check for secure context (required for getUserMedia)
    if (!window.isSecureContext && window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1') {
      showCameraError('Camera access requires a secure context (HTTPS). Please access the site via localhost or an SSL-enabled domain.');
      return;
    }

    // Stop existing stream if any
    stopStreaming();

    // Enumerate cameras first to help with permissions
    enumerateCameras().then(function(cameraInfo) {
      // Try to get user media - prefer built-in/laptop camera
      const videoConstraints = { 
        facingMode: 'user',
        width: { ideal: 640 },
        height: { ideal: 480 }
      };
      
      // If we found a preferred (built-in) camera, use its deviceId
      if (cameraInfo.preferred) {
        videoConstraints.deviceId = { exact: cameraInfo.preferred.deviceId };
        console.log('[Camera] Using preferred camera:', cameraInfo.preferred.label);
      }
      
      navigator.mediaDevices.getUserMedia({ 
        video: videoConstraints,
        audio: false 
      })
      .then(function(mediaStream) {
        cameraStream = mediaStream;
        stream.srcObject = mediaStream;
        stream.play().then(function() {
          console.log('[Camera] Camera stream started successfully - video only mode');
          cameraRetryCount = 0; // Reset retry counter on success
        }).catch(function(playErr) {
          console.error('[Camera] Error playing stream:', playErr);
          showCameraError('Error playing camera stream. Please try again.');
        });
      })
      .catch(function(err) {
        console.error('[Camera] Unable to access camera:', err);
        
        // Handle specific error types
        if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
          showCameraError('Camera permission denied. Please allow camera access in your browser settings and refresh the page.');
        } else if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
          showCameraError('No camera found on your device. Please connect a camera and try again.');
        } else if (err.name === 'NotReadableError' || err.name === 'TrackStartError') {
          console.log('[Camera] Camera busy, trying fallback...');
          // Fallback: try any available camera with minimal constraints
          navigator.mediaDevices.getUserMedia({ video: true, audio: false })
          .then(function(mediaStream) {
            cameraStream = mediaStream;
            stream.srcObject = mediaStream;
            stream.play();
            console.log('[Camera] Fallback camera started successfully');
            cameraRetryCount = 0;
          })
          .catch(function(err2) {
            console.error('[Camera] Fallback camera also failed:', err2);
            showCameraError('Camera is being used by another application (Zoom, Teams, etc.). Please close other apps using the camera.');
          });
        } else {
          showCameraError('Unable to access camera: ' + err.message);
        }
      });
    });
  }
  
  function stopStreaming() {
  
    if( null != cameraStream ) {
      var track = cameraStream.getTracks()[ 0 ];
      track.stop();
      stream.load();
      cameraStream = null;
    }
    
    // Cleanup MediaPipe
    if (mediaPipeProctor) {
      mediaPipeProctor.destroy();
      mediaPipeProctor = null;
      mediaPipeInitialized = false;
    }
  }
  
  /**
   * Initialize MediaPipe FaceMesh for face detection
   */
  async function initializeMediaPipe() {
    if (mediaPipeInitialized) return;
    
    try {
      console.log('[MediaPipe] Initializing FaceMesh...');
      
      // Create MediaPipe proctoring instance
      mediaPipeProctor = new MediaPipeProctoring();
      
      // Set callback for results
      mediaPipeProctor.setCallback(function(result) {
        faceDetectionResult = result;
        console.log('[MediaPipe] Detection:', result);
      });
      
      // Initialize
      const success = await mediaPipeProctor.initialize();
      
      if (success) {
        mediaPipeInitialized = true;
        console.log('[MediaPipe] FaceMesh ready for proctoring');
      } else {
        console.warn('[MediaPipe] Failed to initialize, falling back to basic mode');
      }
    } catch (error) {
      console.error('[MediaPipe] Initialization error:', error);
      mediaPipeInitialized = false;
    }
  }
  
  /**
   * Update warning overlays based on face detection results
   */
  function updateFaceDetectionWarnings(result) {
    let warningMessage = '';
    let warningType = ''; // 'error' for red, 'warning' for yellow
    
    // Check for no face
    if (result.face_count === 0) {
      warningMessage = '⚠️ No face detected';
      warningType = 'error';
    }
    // Check for multiple faces
    else if (result.face_count >= 2) {
      warningMessage = '⚠️ Multiple faces detected';
      warningType = 'error';
    }
    // Check for suspicious gaze (3+ consecutive frames)
    else if (result.consecutive_off_gaze >= 3) {
      warningMessage = '⚠️ Looking away from screen';
      warningType = 'warning';
    }
    
    // Update overlay
    const warningOverlay = document.getElementById('face-detection-warning');
    if (warningOverlay) {
      if (warningMessage) {
        warningOverlay.textContent = warningMessage;
        warningOverlay.className = 'face-warning-overlay ' + warningType;
        warningOverlay.style.display = 'block';
      } else {
        warningOverlay.style.display = 'none';
      }
    }
  }
  
  function captureSnapshot() {
  
    if( null != cameraStream ) {
      var ctx = capture.getContext( '2d' );
      var img = new Image();
      ctx.drawImage( stream, 0, 0, capture.width, capture.height );
      img.src = capture.toDataURL( "image/png" );
      img.width	= 340;
      var d1 = capture.toDataURL("image/png");
      var res = d1.replace("data:image/png;base64,", "");

      // Voice detection disabled - send status to backend
      var voiceStatus = "disabled";
      var voiceDb = 0;
      
      // MediaPipe FaceMesh detection
      var faceCount = 1; // Default: assume 1 face
      var gazeDirection = 'forward';
      var headPose = 'straight';
      
      if (mediaPipeInitialized && mediaPipeProctor) {
        // Process frame with MediaPipe
        mediaPipeProctor.processFrame(stream).then(function(result) {
          if (result) {
            faceCount = result.face_count;
            gazeDirection = result.gaze_direction;
            headPose = result.head_pose;
            
            // Update warning overlays
            updateFaceDetectionWarnings(result);
          }
        }).catch(function(err) {
          console.error('[MediaPipe] Error processing frame:', err);
        });
        
        // Use last known result if available
        if (faceDetectionResult) {
          faceCount = faceDetectionResult.face_count;
          gazeDirection = faceDetectionResult.gaze_direction;
          headPose = faceDetectionResult.head_pose;
        }
      }

      if(res) {
        $.post("/feed_frame",{
          data : {
            'imgData': res,
            'voice_db': voiceDb,
            'voice_status': voiceStatus,
            'testid': tid,
            'face_count': faceCount,
            'gaze_direction': gazeDirection,
            'head_pose': headPose
          }
        }).done(function(data){
          console.log('[Proctoring] Frame processed successfully');
        }).fail(function(xhr, status, error) {
          console.error('[Proctoring] Error sending frame:', error);
        });
      }
    } 
    setTimeout(captureSnapshot, 5000);
  }

$(document).ready( function() {
    var url = window.location.href;
    var list = url.split('/');
    $('.question').remove();
    if (url.includes('/give-test/')) {
        $.ajax({
            type:"POST",
            url:"/randomize",
            dataType:"json",
            data : {id: list[list.length-1]},
            success: function(temp) {
                nos = temp;
                display_ques(1);
                make_array();
                ques_grid();
            }
        });
        
        // Initialize MediaPipe after page load
        setTimeout(function() {
            initializeMediaPipe();
        }, 2000); // Wait 2 seconds for camera to start
    }
    var time = parseInt($('#time').text()), display = $('#time');
    startTimer(time, display);
    sendTime();
    flag_time = true;

})

var unmark_all = function() {
    $('#options td').each(function(i) 
    {
        $(this).css("background-color",'rgba(0, 0, 0, 0)');
    });
}

var display_ques = function(move) {
    unmark_all();
    $.ajax({
        type: "POST",
        dataType: 'json',
        data : {flag: 'get', no: nos[curr]},
        success: function(temp) {
            $('#que').text(temp['q']);
            $('#a').text('𝐀.  '+temp['a']);
            $('#b').text('𝐁.  '+temp['b']);
            $('#c').text('𝐂.  '+temp['c']);
            $('#d').text('𝐃.  '+temp['d']);
            $('#queid').text('Question No. '+ (move));
            $('#mark').text('Marks: '+temp['marks']);
            if(data[curr+1].marked != null)
               $('#' + data[curr+1].marked).css("background-color",'rgba(0, 255, 0, 0.6)');
        },
        error: function(error){
            console.log("Here is the error res: " + JSON.stringify(error));
        }
    });
}
var flag_time = true;
function startTimer(duration, display) {
    var timer = duration,hours, minutes, seconds;
    
    var interval = setInterval(function () {
        console.log(timer);
        hours = parseInt(timer / 3600 ,10);
        minutes = parseInt((timer%3600) / 60, 10);
        seconds = parseInt(timer % 60, 10);
        hours = hours < 10 ? "0" + hours : hours;
        minutes = minutes < 10 ? "0" + minutes : minutes;
        seconds = seconds < 10 ? "0" + seconds : seconds;

        display.text(hours + ":" + minutes + ":" + seconds);

        if (--timer < 0) {
            finish_test();
            clearInterval(interval);
            flag_time = false;
        }
    }, 1000);
}

function finish_test() {
    $('#msg').addClass('alert-info');
    $('#msg').append("Test submitted successfully");
    $.ajax({
        type: "POST",
        dataType: "json",
        data: {flag: 'completed'},
        success: function(data) {
            window.location.replace('/student_index');
        }
    });    
}

function sendTime() {
    var intervalTime = setInterval(function() {
        if(flag_time == false){
            clearInterval(intervalTime);
        }
        var time = $('#time').text();
        var [hh,mm,ss] = time.split(':');
        hh = parseInt(hh);
        mm = parseInt(mm);
        ss = parseInt(ss);
        var seconds = hh*3600 + mm*60 + ss;
        $.ajax({
            type: 'POST',
            dataType: "json",
            data: {flag:'time', time: seconds},
        });
        if(flag_time == false){
            clearInterval(intervalTime);
        }
    }, 5000);
}

$(document).on('click', '#next', function(e){
    e.preventDefault();
    curr += 1;
    display_ques(curr+1);
    
});

$(document).on('click', '#prev', function(e){
    e.preventDefault();
    curr -= 1;
    display_ques(curr+1);
    
});

$('#submit').on('click', function(e){
    e.preventDefault();
    var marked;
    if(flag_time == false){
        window.location.replace('/student_index');
        return;
    }
    $('#options td').each(function(i) 
    {
        if($(this).css("background-color") != 'rgba(0, 0, 0, 0)'){
            marked =  $(this).attr('id');
            data[curr+1].marked= marked;
            data[curr+1].status = SUBMITTED;
            $('#question-list').empty();
            ques_grid();
        }
    });
    $.ajax({
        type: "POST",
        dataType: 'json',
        data : {flag: 'mark', qid: nos[curr], ans: marked},
        success: function(data) {
            console.log('Answer posted')
        },
        error: function(error){
            console.log("Here is the error res: " + JSON.stringify(error));
        }
    });
    $('#next').trigger('click');
});

$('#bookmark').on('click', function(e){
    var status = data[curr+1].status;
    if( status == MARKED)
    {
        data[curr+1].status = MARKED_BOOKMARKED;
        $('#question-list').empty();
        ques_grid();
    }
    else if(status == SUBMITTED)
    {
        data[curr+1].status = SUBMITTED_BOOKMARKED;
        $('#question-list').empty();
        ques_grid();
    }
    else
    {
        data[curr+1].status = BOOKMARKED;
        $('#question-list').empty();
        ques_grid();
    }

});



$('#options').on('click', 'td', function(){
    if ($(this).css("background-color") != 'rgba(0, 255, 0, 0.6)') {
        var clicked = $(this).attr('id');
        var que = $('#queid').attr('id');
        unmark_all();
        $(this).css("background-color",'rgba(0, 255, 0, 0.6)');
        data[curr+1].status = MARKED;
        data[curr+1].marked = $(this).attr('id');
    }
    else {
        $(this).css("background-color",'rgba(0, 0, 0, 0)');
        data[curr+1].status = NOT_MARKED;
        data[curr+1].marked = null;
    }
});

var submit_overlay_display = true;
$('#finish').on("click", function(e) {
     funSubmitExam();

});

var marked = function() {
    var count = 0;
    for(var i=1;i<=nos.length;i++){
        if(data[i].status == SUBMITTED || data[i].status == SUBMITTED_BOOKMARKED){
            count++;
            $('#question-list').empty();
            ques_grid();
        } 
    }
    return count;
}

var ques_grid = function() {
    document.getElementById("overlay").style.display = "block";
    for(var i=1;i<=nos.length;i++) {
        var color = '';
        var status = data[i].status;
        if(status == NOT_MARKED)
        {
            color = '#1976D2';
        }
        else if(status == SUBMITTED)
        {
            color = '#42ed62';
        }
        else if(status == BOOKMARKED || status == SUBMITTED_BOOKMARKED)
        {
            color = '#e6ed7b';
        }
        else{
            color = '#f44336';
        }
        j = i<10 ? "0" + i: i
        $('#question-list').append('<div class="col-sm-2"><button class="btn btn-primary" style="background-color:' + color + '; color:white;"><div class="question" style="background-color:' + color + '; color:white;">' + j + '</div></div></div>');
    }
    $('.question').click(function() {
        var id = parseInt($(this).text());
        curr = id-1;
        display_ques(curr+1);
    });
}

var make_array = function() {
    for(var i=0; i<nos.length; i++){
        data[i+1] = {marked : null, status: NOT_MARKED}; 
    }
    var txt = document.createElement('textarea');
    txt.innerHTML = answers;
    answers = txt.value;
    answers = JSON.parse(answers);
    for(var key in answers) {
        data[parseInt(key)+1].marked = answers[key]
        data[parseInt(key)+1].status = SUBMITTED;
    }
}

function funSubmitExam()
{
    var count = marked();
    var remaining = nos.length - count;
  Swal.fire({
  title: '<strong>FINISH EXAM</strong>',
  icon: 'warning',
  html:
    '<table><tr><td>TOTAL QUESTIONS:</td><td>'+nos.length+'</td></tr><tr><td>ATTEMPTED:</td><td>'+count+'</td></tr><tr><td>REMAINING:</td><td>'+remaining+'</td></tr></table>' ,
  showCloseButton: false,
  showCancelButton: true,
  focusConfirm: true,
  confirmButtonText:
    'OK, FINISH MY EXAM!',
  confirmButtonAriaLabel: 'We are abide by rules!'
}).then((result) => {
  if (result.isConfirmed) {
    finish_test();
  }
})
}

  window.addEventListener('selectstart', function(e){ e.preventDefault(); });
  $(document).ready(function () {
      $('body').bind('select cut copy paste', function (e) {
          e.preventDefault();
      });
      
      $("body").on("contextmenu",function(e){
          return false;
      });
  });

  document.addEventListener('keyup', (e) => {
  if (e.key == 'PrintScreen') {
  navigator.clipboard.writeText('');
  alert('Screenshots disabled!');
  }
  });
  
  document.addEventListener('keydown', (e) => {
  if (e.ctrlKey && e.key == 'p') {
  alert('This section is not allowed to print or export to PDF');
  e.cancelBubble = true;
  e.preventDefault();
  e.stopImmediatePropagation();
  }
  });

  // Camera Switch Functionality
  var currentCameraIndex = 0;
  var availableCameras = [];

  async function getAvailableCameras() {
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const videoDevices = devices.filter(device => device.kind === 'videoinput');
      console.log('[Camera Switch] Available cameras:', videoDevices.length);
      videoDevices.forEach((device, index) => {
        console.log(`[Camera Switch] ${index + 1}. ${device.label || 'Camera ' + (index + 1)}`);
      });
      return videoDevices;
    } catch (err) {
      console.error('[Camera Switch] Error enumerating devices:', err);
      return [];
    }
  }

  async function switchCamera() {
    try {
      console.log('[Camera Switch] Switching camera...');
      
      // Get available cameras
      availableCameras = await getAvailableCameras();
      
      if (availableCameras.length <= 1) {
        console.log('[Camera Switch] Only one camera available, cannot switch');
        alert('Only one camera is available on your device.');
        return;
      }
      
      // Stop current camera stream
      if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
        cameraStream = null;
      }
      
      // Move to next camera
      currentCameraIndex = (currentCameraIndex + 1) % availableCameras.length;
      const selectedCamera = availableCameras[currentCameraIndex];
      
      console.log('[Camera Switch] Switching to:', selectedCamera.label || 'Camera ' + (currentCameraIndex + 1));
      
      // Start new stream with selected camera
      const newStream = await navigator.mediaDevices.getUserMedia({
        video: { 
          deviceId: { exact: selectedCamera.deviceId },
          width: { ideal: 640 },
          height: { ideal: 480 }
        },
        audio: false
      });
      
      cameraStream = newStream;
      stream.srcObject = newStream;
      
      await stream.play();
      console.log('[Camera Switch] Successfully switched to camera:', currentCameraIndex + 1);
      
      // Update status
      const statusEl = document.getElementById('cameraStatus');
      if (statusEl) {
        statusEl.textContent = 'Camera switched successfully!';
        setTimeout(() => {
          statusEl.textContent = 'Camera active';
        }, 2000);
      }
      
    } catch (err) {
      console.error('[Camera Switch] Error switching camera:', err);
      alert('Failed to switch camera: ' + err.message);
    }
  }

  // Add event listener for camera switch button
  document.addEventListener('DOMContentLoaded', function() {
    const switchBtn = document.getElementById('btn-switch-camera');
    if (switchBtn) {
      switchBtn.addEventListener('click', switchCamera);
      console.log('[Camera Switch] Switch button initialized');
    }
  });
  