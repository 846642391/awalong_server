from flask import *;
import logging;
import datetime;
import random;
import re;
import sys;
import os;
import configparser;
from threading import Thread;
from time import sleep;



app=Flask(__name__);
# app.debug=1;
app.secret_key="2fT4FRTcTjPJnsS1";



ip="0.0.0.0";
port=80;
black_list=[];
white_list_enabled=0;
white_list=[];



characters=[
	{"id":0,"name":"玩家","variable_name":"player","description":"[无阵营]无描述."},
	{"id":1,"name":"梅林","variable_name":"meilin","description":"[蓝方]知晓红方玩家,但不要让刺客知道自己的身份.帮助完成任务."},
	{"id":2,"name":"派西维尔","variable_name":"paixiweier","description":"[蓝方]知晓梅林和莫干那的位置,但无法辨别具体身份.帮助完成任务."},
	{"id":3,"name":"忠臣","variable_name":"zhongchen","description":"[蓝方]无技能.帮助完成任务."},
	{"id":4,"name":"莫干那","variable_name":"moganna","description":"[红方]混淆派西维尔的视角.阻止完成任务."},
	{"id":5,"name":"莫德雷德","variable_name":"modeleide","description":"[红方]无法被梅林所知.阻止完成任务."},
	{"id":6,"name":"刺客","variable_name":"cike","description":"[红方]在蓝方完成任务之时刺杀梅林.阻止完成任务."},
	{"id":7,"name":"奥伯伦","variable_name":"aobolun","description":"[红方]与红方其他玩家互不相认.阻止完成任务."},
];
status_name=["等待游戏开始","%s号玩家发言中","等待车长选择车队","任务日间投票","任务夜间投票","等待刺客发动技能","等待进入下一阶段"];



player_list=[];
player_count=5;
vote_time_limit=20000;
speak_time_limit=120000;
buffer_time_limit=3000;
mission_require=[2,3,2,2,3];
protect_round=[];
reject_round_limit=5;



msg_list=[];
is_game_started=0;
speaking_player=-1;
end_time=0;
status=0;
mission_player=[];
mission_handler=-1;
agreement1=0;
agreement1_list=[];
agreement1_voted=[];
agreement2=1;
agreement2_list=[];
agreement2_voted=[];
rounds=-1;
mission_success_rounds=0;
mission_success_rounds_red=0;
need_mission_success_rounds=0;
skipped=0;
success_kill=0;



meilin=1;
paixiweier=1;
zhongchen=1;
moganna=1;
modeleide=0;
cike=1;
aobolun=0;



def ASync(f):
	def wrapper(*args,**kwargs):
		thr=Thread(target=f,args=args,kwargs=kwargs);
		thr.start();
	return wrapper;

def now():
	return int(datetime.datetime.now().timestamp()*1000);

def read_ini():
	global ip,port,player_count,player_list,vote_time_limit,speak_time_limit,need_mission_success_rounds,reject_round_limit;
	global buffer_time_limit,mission_require,protect_round;
	global meilin,paixiweier,zhongchen,moganna,modeleide,cike,aobolun;
	default_ini="[option]\nip=0.0.0.0\nport=80\nvote_time_limit=20\nspeak_time_limit=120\nbuffer_time_limit=3\nmission_require=2 3 2 2 3\nprotect_round=\nreject_round_limit=5\n[character]\nmeilin=1\npaixiweier=1\nzhongchen=1\nmoganna=1\nmodeleide=0\ncike=1\naobolun=0\n";
	conf=configparser.ConfigParser();
	ini_file=sys.argv[1] if len(sys.argv)>=2 else "ddz.ini";
	if(not os.path.exists(ini_file)):
		logging.warning("配置文件不存在,正在创建中!");
		t=open(ini_file,"w",encoding="utf-8");
		t.write(default_ini);
		t.close();
	conf.read(ini_file,encoding="utf-8");
	try:
		ip=conf["option"]["ip"];
		port=conf["option"].getint("port");
		vote_time_limit=conf["option"].getint("vote_time_limit")*1000;
		speak_time_limit=conf["option"].getint("speak_time_limit")*1000;
		buffer_time_limit=conf["option"].getint("buffer_time_limit")*1000;
		mission_require=list(map(int,conf["option"]["mission_require"].split()));
		protect_round=list(map(int,conf["option"]["protect_round"].split()));
		reject_round_limit=conf["option"].getint("reject_round_limit");
		meilin=conf["character"].getint("meilin");
		paixiweier=conf["character"].getint("paixiweier");
		zhongchen=conf["character"].getint("zhongchen");
		moganna=conf["character"].getint("moganna");
		modeleide=conf["character"].getint("modeleide");
		cike=conf["character"].getint("cike");
		aobolun=conf["character"].getint("aobolun");
		player_count=meilin+paixiweier+zhongchen+moganna+modeleide+cike+aobolun;
		player_list=[None for i in range(player_count)];
	except KeyError as ke:
		logging.error("键'%s'不存在!"%str(ke));
		logging.error("请在解决后再重启服务器!");
		exit(1);
	except ValueError as ve:
		logging.error("出现系统无法接受的值:%s"%str(ve));
		logging.error("请在解决后再重启服务器!");
		exit(1);
	except Exception as e:
		logging.error("发生异常:%s"%str(e));
		logging.error("请在解决后再重启服务器!");
		exit(1);
	if(not(len(mission_require)&1)):
		logging.error("游戏要求任务总轮数必须为奇数");
		logging.error("请在解决后再重启服务器!");
		exit(1);
	else:
		need_mission_success_rounds=len(mission_require)//2+1;
		



@ASync
def disconnect_player():
	while(1):
		for i in player_list:
			if(i is None):continue;
			if(now()-i["lastactive"]>5000 and is_game_started==0):
				add_msg(-1,"%s 已退出游戏"%get_player_full_name(i["name"]));
				player_list[player_list.index(i)]=None;
				change_all_attr("player_update");
			if(now()-i["lastactive"]>5000 and is_game_started):
				add_msg(-1,"%s 已离线"%get_player_full_name(i["name"]));
		sleep(5);

def get_player_by_name(name):
	for i in player_list:
		if(i is None):
			continue;
		if(i["name"]==name):
			return i;
	return {};

def get_player_index_by_name(name):
	for i in range(player_count):
		if(player_list[i] is None):
			continue;
		if(player_list[i]["name"]==name):
			return i;
	return -1;

def is_game_full():
	for i in player_list:
		if(i is None):
			return 0;
	return 1;

def is_banned(ip):
	if(ip in black_list):
		return 1;
	return 0;

def is_whitelisted(ip):
	if(not white_list_enabled):
		return 1;
	if(ip in white_list):
		return 1;
	return 0;

def join_player(name,ip):
	for i in range(player_count):
		if(player_list[i] is None):
			player_list[i]={
				"name":name,
				"ip":ip,
				"character":0,
				"lastactive":now(),
				"viewd":["" for i in range(player_count)],
				"lastspeak":now(),
				"player_update":1,
				"fw_update":0,
				"ready":0,
			};
			session["name"]=name;
			session["index"]=i;
			session["ip"]=ip;
			return 1;
	return 0;

def get_other_player_character(myindex):
	ret_list=[characters[0]["name"] for i in range(player_count)];
	ret_list[myindex]=characters[player_list[myindex]["character"]]["name"];
	if(player_list[myindex]["character"]==1):
		known_by_meilin=[4,6,7];
		for i in range(player_count):
			if(player_list[i] is None):
				continue;
			if(player_list[i]["character"] in known_by_meilin):
				ret_list[i]="红方";
	if(player_list[myindex]["character"]==2):
		known_by_paixiweier=[1,4];
		for i in range(player_count):
			if(player_list[i] is None):
				continue;
			if(player_list[i]["character"] in known_by_paixiweier):
				ret_list[i]="梅林?";
	red_known=[4,5,6];
	if(player_list[myindex]["character"] in red_known):
		for i in range(player_count):
			if(player_list[i] is None):
				continue;
			if(player_list[i]["character"] in red_known):
				ret_list[i]=characters[player_list[i]["character"]]["name"];
	return ret_list;

def add_msg(index,msg):
	if(index>=0):
		name=player_list[index]["name"];
	else:
		name="-";
	msg_list.append({
		"msg_index":msg_list[-1]["msg_index"]+1,
		"index":index+1,
		"name":name,
		"msg":msg,
	});
	return 1;

def get_player_full_name(name):
	index=get_player_index_by_name(name);
	return "[%d]%s"%(index+1,name);

def change_all_attr(attr,a=1):
	for i in range(player_count):
		if(player_list[i] is None):
			continue;
		player_list[i][attr]=a;

def resetgame():
	global player_list,is_game_started,status,mission_success_rounds,mission_success_rounds_red,success_kill,end_time;
	for i in range(player_count):
		player_list[i]["ready"]=0;
		player_list[i]["character"]=0;
	is_game_started=0;
	mission_success_rounds=0;
	mission_success_rounds_red=0;
	status=0;
	success_kill=0;
	end_time=0;




@ASync
def game():
	global end_time,speaking_player,is_game_started,status,mission_handler,skipped,mission_player,rounds,mission_success_rounds,mission_success_rounds_red;
	global agreement1,agreement1_list,agreement1_voted;
	global agreement2,agreement2_list,agreement2_voted;
	character_list=[];
	character_list+=[1 for i in range(meilin)];
	character_list+=[2 for i in range(paixiweier)];
	character_list+=[3 for i in range(zhongchen)];
	character_list+=[4 for i in range(moganna)];
	character_list+=[5 for i in range(modeleide)];
	character_list+=[6 for i in range(cike)];
	character_list+=[7 for i in range(aobolun)];
	agreement1=0;
	agreement1_list=[1 for i in range(player_count)];
	agreement1_voted=[1 for i in range(player_count)];
	agreement2=0;
	agreement2_list=[1 for i in range(player_count)];
	agreement2_voted=[1 for i in range(player_count)];
	random_character=random.sample(character_list,player_count);
	is_game_started=1;
	rounds=0;
	mission_player=[0 for i in range(player_count)];
	mission_handler=random.randint(0,player_count-1);
	for i in range(player_count):
		player_list[i]["character"]=random_character[i];
	change_all_attr("player_update");
	while(rounds<len(mission_require)):
		reject_round=0;
		rounds+=1;
		while(1):
			status=1;
			change_all_attr("fw_update");
			mission_handler=(mission_handler+1)%player_count;
			mission_player=[0 for i in range(player_count)];
			add_msg(-1,"第%d轮,本轮车长为%d号玩家,需要%d个玩家上车"%(rounds,mission_handler+1,mission_require[rounds-1]));
			if(rounds in protect_round):
				add_msg(-1,"本轮为保护轮,需要2票拒绝才能使任务失败");
			speaking_count=0;
			speaking_player=(mission_handler+1)%player_count;
			while(speaking_count<player_count):
				speaking_count+=1;
				add_msg(-1,"%d号玩家请发言"%(speaking_player+1));
				end_time=now()+speak_time_limit;
				while(now()<end_time and not skipped):
					sleep(.5);
				add_msg(-1,"%d号玩家发言结束"%(speaking_player+1));
				skipped=0;
				speaking_player=(speaking_player+1)%player_count;
			status=6;
			end_time=now()+buffer_time_limit;
			sleep(buffer_time_limit/1000);
			status=2;
			add_msg(-1,"开始选择车队");
			end_time=now()+vote_time_limit;
			change_all_attr("fw_update");
			while(now()<end_time and not skipped):
				sleep(.5);
			if(skipped==0):
				mission_player1=sorted(random.sample(list(range(0,player_count-1)),mission_require[rounds-1]));
				for i in mission_player1:
					mission_player[i]=1;
			skipped=0;
			temp_string="";
			for i in range(player_count):
				if(mission_player[i]):
					temp_string+="%d号 "%(i+1);
			add_msg(-1,"车长选择了%s玩家"%temp_string);
			status=6;
			change_all_attr("fw_update");
			end_time=now()+buffer_time_limit;
			sleep(buffer_time_limit/1000);
			if(reject_round<reject_round_limit):
				status=3;
				add_msg(-1,"是否同意由这些玩家完成任务");
				end_time=now()+vote_time_limit;
				agreement1=0;
				agreement1_list=[1 for i in range(player_count)];
				agreement1_voted=[1 for i in range(player_count)];
				change_all_attr("fw_update");
				while(now()<end_time and agreement1<player_count-mission_require[rounds-1]):
					sleep(.5);
				add_msg(-1,"日间投票已结束,投票结果如下");
				agrees=0;
				for i in range(player_count):
					if(mission_player[i]):
						continue;
					if(agreement1_list[i]):
						add_msg(-1,"%s - 同意"%get_player_full_name(player_list[i]["name"]));
						agrees+=1;
					else:
						add_msg(-1,"%s - 拒绝"%get_player_full_name(player_list[i]["name"]));
				if(agrees>(player_count-mission_require[rounds-1])//2):
					add_msg(-1,"结论 - 通过投票,即将进入夜间投票阶段");
					break;
				else:
					add_msg(-1,"结论 - 未通过投票,即将重新选择车长及车队");
					reject_round+=1;
			else:
				add_msg(-1,"投票轮数过多,强制通过投票,即将进入夜间投票阶段");
				break;
		end_time=now()+buffer_time_limit;
		status=6;
		change_all_attr("fw_update");
		sleep(buffer_time_limit/1000);
		status=4;
		add_msg(-1,"是否同意完成任务");
		agreement2=0;
		agreement2_list=[1 for i in range(player_count)];
		agreement2_voted=[1 for i in range(player_count)];
		end_time=now()+vote_time_limit;
		change_all_attr("fw_update");
		while(now()<end_time and agreement2<mission_require[rounds-1]):
			sleep(.5);
		disagrees=0;
		for i in range(player_count):
			if(i not in mission_player):
				continue;
			if(agreement2_list[i]==0):
				disagrees+=1;
		if(disagrees==0 or (rounds in protect_round and disagrees<=1)):
			mission_success_rounds+=1;
			add_msg(-1,"投票结束,结论 - 任务成功");
		else:
			mission_success_rounds_red+=1;
			add_msg(-1,"投票结束,结论 - 任务失败");
		add_msg(-1,"第%d轮结束,比分 - 蓝方(%d) 红方(%d)"%(rounds,mission_success_rounds,mission_success_rounds_red));
		add_msg(-1,"");
		status=6;
		end_time=now()+buffer_time_limit;
		sleep(buffer_time_limit/1000);
		if(mission_success_rounds>=need_mission_success_rounds or mission_success_rounds_red>=need_mission_success_rounds):
			break;
	if(mission_success_rounds>=need_mission_success_rounds):
		if(cike):
			status=5;
			change_all_attr("fw_update");
			end_time=now()+vote_time_limit;
			while(now()<end_time and not skipped):
				sleep(.5);
			if(not skipped):
				add_msg("刺客未选择击杀任何玩家");
			skipped=0;
			if(success_kill):
				add_msg(-1,"游戏已结束,红方胜利");
			else:
				add_msg(-1,"游戏已结束,蓝方胜利");
		else:
			add_msg(-1,"游戏已结束,蓝方胜利");
	else:
		add_msg(-1,"游戏已结束,红方胜利");
	add_msg(-1,"玩家角色:");
	for i in range(player_count):
		add_msg(-1,"%s - %s"%(get_player_full_name(player_list[i]["name"]),characters[player_list[i]["character"]]["name"]));
	resetgame();
	change_all_attr("player_update");
	return;
				




@app.route("/login")
def r_login():
	return render_template("login.html");

@app.route("/login/p",methods=["POST"])
def r_login_p():
	request_name=request.form.get("name");
	request_ip=request.remote_addr;
	if(is_banned(request_ip)):
		return jsonify({"code":1,"msg":"您的IP地址已被服务器封禁"});
	if(not is_whitelisted(request_ip)):
		return jsonify({"code":1,"msg":"您不在此服务器的白名单内"});
	if(not re.match("^[0-9A-Za-z_]{3,16}$",request_name)):
		return jsonify({"code":1,"msg":"用户名不符规则"});
	if(re.match("^\d+$",request_name)):
		return jsonify({"code":1,"msg":"用户名不符规则"});
	if(get_player_index_by_name(request_name)!=-1):
		return jsonify({"code":1,"msg":"用户名已存在"});
	if(is_game_full()):
		return jsonify({"code":1,"msg":"玩家已满"});
	join_player(request_name,request_ip);
	add_msg(-1,"%s 已加入游戏"%get_player_full_name(request_name));
	change_all_attr("player_update");
	return jsonify({"code":0,"msg":"登陆成功"});
		
@app.route("/")
def r():
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return redirect("/login");
	return render_template("game.html");

@app.route("/getcharacter")
def r_getcharacter():
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return jsonify({"code":1,"msg":"用户未登陆"});
	player_list[session["index"]]["viewd"]=get_other_player_character(session["index"]);
	ret_list=[];
	for i in range(player_count):
		if(player_list[i] is None):
			ret_list.append({
				"name":"",
				"character":player_list[session["index"]]["viewd"][i],
			});
		else:
			ret_list.append({
				"name":player_list[i]["name"],
				"character":player_list[session["index"]]["viewd"][i],
			});
	return jsonify({"code":0,"content":ret_list,"msg":""});

@app.route("/getmsg")
def r_getmsg():
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return jsonify({"code":1,"msg":"用户未登陆"});
	idx=request.args.get("i");
	idx=int(idx);
	ret_list=msg_list[idx+1:];
	return jsonify({"code":0,"content":ret_list,"msg":""});

@app.route("/sendmsg/p",methods=["POST"])
def r_sendmsg_p():
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return jsonify({"code":1,"msg":"用户未登陆"});
	if(is_game_started and (speaking_player!=session["index"] or status!=1)):
		return jsonify({"code":1,"msg":"用户不可发言"});
	if(now()-player_list[session["index"]]["lastspeak"]<2000):
		return jsonify({"code":1,"msg":"发言频率过高,请稍后再试"});
	player_list[session["index"]]["lastspeak"]=now();
	msg=request.form.get("msg");
	if(msg=="" or msg.isspace()):
		return jsonify({"code":1,"msg":"消息不能为空"});
	if(len(msg)>=256):
		return jsonify({"code":1,"msg":"发言过长,请缩短后再试"});
	add_msg(session["index"],msg);
	return jsonify({"code":0,"msg":""});

@app.route("/getlastmsgindex")
def r_getlastmsgindex():
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return jsonify({"code":1,"msg":"用户未登陆"});
	return jsonify({"code":0,"content":msg_list[-1]["msg_index"],"player_count":player_count,"msg":""});

@app.route("/getupdate")
def r_getgupdate():
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return jsonify({"code":1,"msg":"用户未登陆"});
	player_list[session["index"]]["lastactive"]=now();
	pu=player_list[session["index"]]["player_update"];
	player_list[session["index"]]["player_update"]=0;
	fu=player_list[session["index"]]["fw_update"];
	player_list[session["index"]]["fw_update"]=0;
	st=status_name[status];
	is_ready=player_list[session["index"]]["ready"];
	speaking=0;
	can_speak=0;
	if(status==1 and speaking_player==session["index"]):
		speaking=1;
	if(speaking or status==0):
		can_speak=1;
	if(status==1):
		st=st%(speaking_player+1);
	tl=max(int((end_time-now())/1000),0);
	return jsonify({"code":0,"need_players":(mission_require[rounds-1] if rounds>0 else 0),"msg":"","player_update":pu,"fw_update":fu,"status":status,"status_name":st,"speaking":speaking,"can_speak":can_speak,"time_left":tl,"speaking_player":speaking_player,"is_ready":is_ready});

@app.route("/ready")
def r_ready():
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return jsonify({"code":1,"msg":"用户未登陆"});
	if(is_game_started):
		return jsonify({"code":1,"msg":"游戏已开始"});
	if(player_list[session["index"]]["ready"]):
		return jsonify({"code":1,"msg":"用户已准备"});
	player_list[session["index"]]["ready"]=1;
	add_msg(-1,"%s已准备!"%get_player_full_name(session["name"]));
	for i in player_list:
		if(i is None):
			break;
		if(i["ready"]==0):
			break;
	else:
		game();
	return jsonify({"code":0,"msg":""});
		
@app.route("/fwupdate")
def r_fwupdate():
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return jsonify({"code":1,"msg":"用户未登陆"});
	ret_value=0;
	if(status==2 and session["index"]==mission_handler):
		ret_value|=1;
	if(status==3 and mission_player[session["index"]]==0):
		ret_value|=2;
	if(status==4 and mission_player[session["index"]]):
		ret_value|=4;
	if(status==5 and player_list[session["index"]]["character"]==6):
		ret_value|=8;
	return jsonify({"code":0,"content":ret_value,"msg":""});

@app.route("/vote/day/p",methods=["POST"])
def r_vote_day_p():
	global agreement1,agreement1_list,agreement1_voted;
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return jsonify({"code":1,"msg":"用户未登陆"});
	if(status==3 and mission_player[session["index"]]==0):
		agree=request.form.get("agree");
		agree=int(agree);
		agreement1+=1;
		agreement1_voted[session["index"]]=1;
		if(agree==0):
			agreement1_list[session["index"]]=0;
		return jsonify({"code":0,"msg":""});
	else:
		return jsonify({"code":1,"msg":"非法投票"});

@app.route("/vote/night/p",methods=["POST"])
def r_vote_night_p():
	global agreement2,agreement2_list,agreement2_voted;
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return jsonify({"code":1,"msg":"用户未登陆"});
	if(status==4 and mission_player[session["index"]]):
		agree=request.form.get("agree");
		agree=int(agree);
		if(player_list[session["index"]]["character"]>=1 and player_list[session["index"]]["character"]<=3):
			if(agree==0):
				return jsonify({"code":1,"msg":"蓝方不能投拒绝票"});
		if(agree==0):
			agreement2_list[session["index"]]=0;
		agreement2_voted[session["index"]]=1;
		agreement2+=1;
		return jsonify({"code":0,"msg":""});
	else:
		return jsonify({"code":1,"msg":"非法投票"});

@app.route("/chooseplayer/p",methods=["POST"])
def r_chooseplayer_p():
	global skipped;
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return jsonify({"code":1,"msg":"用户未登陆"});
	if(status==2 and session["index"]==mission_handler):
		cpl=request.form.get("choosed");
		cpl=sorted(list(map(int,cpl.split())));
		for i in range(len(cpl)):
			if(i>0 and cpl[i]==cpl[i-1]):
				return jsonify({"code":1,"msg":"非法数据"});
			if(cpl[i]>=player_count):
				return jsonify({"code":1,"msg":"非法数据"});
		if(len(cpl)!=mission_require[rounds-1]):
			return jsonify({"code":1,"msg":"请调整人数"});
		for i in cpl:
			mission_player[i]=1;
		skipped=1;
		return jsonify({"code":0,"msg":""});

@app.route("/killplayer/p",methods=["POST"])
def r_killplayer_p():
	global skipped,success_kill;
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return jsonify({"code":1,"msg":"用户未登陆"});
	if(status==5 and player_list[session["index"]]["character"]==6):
		cpl=request.form.get("choosed");
		try:
			cpl=int(cpl);
		except Exception as e:
			return jsonify({"code":1,"msg":"非法数据"});
		if(cpl>=player_count):
			return jsonify({"code":1,"msg":"非法数据"});
		if(player_list[cpl]["character"]==1):
			success_kill=1;
		add_msg(-1,"刺客%d号玩家选择刺杀%d号玩家!"%(session["index"]+1,cpl+1));
		skipped=1;
		return jsonify({"code":0,"msg":""});

@app.route("/skipssg")
def r_skipssg():
	global skipped;
	if("name" not in session or get_player_index_by_name(session["name"])==-1):
		return jsonify({"code":1,"msg":"用户未登陆"});
	if(is_game_started and status==1 and speaking_player==session["index"]):
		skipped=1;
		return jsonify({"code":0,"msg":""});
	return jsonify({"code":1,"msg":"非法操作"});

@app.route("/bxck")
def r_bxck():
	return render_template(
		"bxck.html",
		meilin=meilin,paixiweier=paixiweier,zhongchen=zhongchen,moganna=moganna,modeleide=modeleide,cike=cike,aobolun=aobolun,
		player_count=player_count,speak_time_limit=speak_time_limit//1000,vote_time_limit=vote_time_limit//1000
	);

@app.route("/help")
def r_help():
	return render_template(
		"help.html"
	);		




msg_list.append({"msg_index":0,"index":-1,"name":"-","msg":"服务器已开启."});
read_ini();
disconnect_player();
app.run(ip,port);