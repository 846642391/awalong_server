let msg_index=0;
let player_count=0;
let player_list_table=document.getElementById("player_list_table");
let chat_window=document.getElementById("chat_window");
let warning_text=document.getElementById("warning_text");
let inputtext=document.getElementById("inputtext");
let status_name=document.getElementById("status_name");
let time_left=document.getElementById("time_left");
let ready_button=document.getElementById("ready_button");
let skipssg_button=document.getElementById("skipssg_button");
let sendmsg_button=document.getElementById("sendmsg_button");
let modal_choose_player=document.getElementById("modal_choose_player");
let modal_vote_day=document.getElementById("modal_vote_day");
let modal_vote_night=document.getElementById("modal_vote_night");
let modal_kill_player=document.getElementById("modal_kill_player");
let ul_chs=document.getElementById("ul_chs");
let ul_chs2=document.getElementById("ul_chs2");
let need_player_count=document.getElementById("need_player_count");

function getlastmsgindex(){
	$.get("/getlastmsgindex",function(res){
		if(!res["code"]){
			msg_index=res["content"];
			player_count=res["player_count"];
		}
	});
}
function getcharacter(){
	$.get("/getcharacter",function(res){
		if(res["code"]==0){
			let li=res["content"];
			player_list_table.innerHTML="";
			ul_chs.innerHTML="";
			ul_chs2.innerHTML="";
			for(let i=0;i<li.length;i++){
				player_list_table.innerHTML+="<tr><td>"+(i+1)+"</td><td>"+li[i]["name"]+"</td><td>"+li[i]["character"]+"</td></tr>";
				ul_chs.innerHTML+="<li><input type=\"checkbox\" id=\"checkbox_"+i+"\"><span>["+(i+1)+"]"+li[i]["name"]+"</span></li>";
				ul_chs2.innerHTML+="<li><input type=\"checkbox\" id=\"checkbox2_"+i+"\"><span>["+(i+1)+"]"+li[i]["name"]+"</span></li>";
			}
		}
	});
}
function getmsg(){
	$.get("/getmsg?i="+msg_index,function(res){
		if(res["code"]==0){
			let li=res["content"];
			for(let i=0;i<li.length;i++){
				if(!li[i]["index"]){
					chat_window.innerHTML+="<div class=\"system_msg\" data-msgindex="+li[i]["msg_index"]+">"+li[i]["msg"]+"</div>"
				}
				else{
					chat_window.innerHTML+="<div class=\"user_msg\" data-msgindex="+li[i]["msg_index"]+">["+li[i]["index"]+"]"+li[i]["name"]+": "+li[i]["msg"]+"</div>"
					
				}
			}
			if(li.length){
				msg_index=li[li.length-1]["msg_index"];
				chat_window.scrollTop=chat_window.scrollHeight;
			}
		}
	});
}
function fw_update(){
	$.get("/fwupdate",function(res){
		if(res["code"]==0){
			let v=res["content"];
			if(v&1)modal_choose_player.style.display="block";
			else modal_choose_player.style.display="none";
			if(v&2)modal_vote_day.style.display="block";
			else modal_vote_day.style.display="none";
			if(v&4)modal_vote_night.style.display="block";
			else modal_vote_night.style.display="none";
			if(v&8)modal_kill_player.style.display="block";
			else modal_kill_player.style.display="none";
		}
	});
}
function getupdate(){
	$.get("/getupdate",function(res){
		if(res["player_update"]){
			getcharacter();
		}
		if(res["fw_update"]){
			fw_update();
		}
		time_left.innerHTML=res["time_left"];
		status_name.innerHTML=res["status_name"];
		if(res["is_ready"])ready_button.disabled=1;
		else ready_button.disabled=0;
		if(res["speaking"])skipssg_button.disabled=0;
		else skipssg_button.disabled=1;
		if(res["can_speak"])sendmsg_button.disabled=0;
		else sendmsg_button.disabled=1;
		need_player_count.innerHTML=res["need_players"];
	});
}
function sendmsg(){
	let msg=inputtext.value;
	warning_text.innerHTML="";
	$.post("/sendmsg/p",{"msg":msg},function(res){
		if(res["code"]){
			warning_text.innerHTML=res["msg"];
		}
		else{
			inputtext.value="";
		}
	});
}
function ready(){
	$.get("/ready",function(res){
		if(res["code"]==0){
			ready_button.disabled=1;
		}
	});
}
function vote_day_agree(){
	modal_vote_day.style.display="none";
	$.post("/vote/day/p",{"agree":1},function(res){
		if(res["code"]==0){
			0;
		}
	});
}
function vote_day_disagree(){
	modal_vote_day.style.display="none";
	$.post("/vote/day/p",{"agree":0},function(res){
		if(res["code"]==0){
			0;
		}
	});
}
function vote_night_agree(){
	modal_vote_night.style.display="none";
	$.post("/vote/night/p",{"agree":1},function(res){
		if(res["code"]==0){
			0;
		}
	});
}
function vote_night_disagree(){
	modal_vote_night.style.display="none";
	$.post("/vote/night/p",{"agree":0},function(res){
		if(res["code"]){
			// warning_text.innerHTML=res["msg"];
			modal_vote_night.style.display="block";
		}
	});
}
function choose_player(){
	modal_choose_player.style.display="none";
	let choosed="";
	warning_text.innerHTML="";
	for(let i=0;i<player_count;i++){
		if(document.getElementById("checkbox_"+i).checked){
			choosed=choosed+i+" ";
		}
	}
	$.post("/chooseplayer/p",{"choosed":choosed},function(res){
		if(res["code"]){
			modal_choose_player.style.display="block";
			warning_text.innerHTML=res["msg"];
		}
	});
}
function choose_player_kill(){
	modal_kill_player.style.display="none";
	let choosed="";
	warning_text.innerHTML="";
	for(let i=0;i<player_count;i++){
		if(document.getElementById("checkbox2_"+i).checked){
			choosed=choosed+i+" ";
		}
	}
	$.post("/killplayer/p",{"choosed":choosed},function(res){
		if(res["code"]){
			modal_choose_player.style.display="block";
			warning_text.innerHTML=res["msg"];
		}
	});
}
function skipssg(){
	$.get("/skipssg",function(res){
		if(res["code"]==0){
			0;
		}
	});
}
window.onload=function(){
	getlastmsgindex();
	getcharacter();
	setInterval(function(){
		getupdate();
		getmsg();
	},1000);
}